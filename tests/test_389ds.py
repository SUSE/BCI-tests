"""Basic tests for the 389-ds Application container image."""

from pathlib import Path
from typing import List
from typing import Optional

import pytest
from _pytest.mark import ParameterSet
from pytest_container.container import BindMount
from pytest_container.container import ContainerData
from pytest_container.container import DerivedContainer
from pytest_container.container import container_and_marks_from_pytest_param
from pytest_container.runtime import LOCALHOST

from bci_tester.data import CONTAINER_389DS_CONTAINERS

_TLS_DIR = Path(__file__).parent / "files" / "389-ds"
_CA_CRT = _TLS_DIR / "ca.crt"
_SERVER_CRT = _TLS_DIR / "server.crt"
_SERVER_KEY = _TLS_DIR / "server.key"

_CUSTOM_TLS_MOUNTS = [
    BindMount(container_path="/data/tls/ca.crt", host_path=str(_CA_CRT)),
    BindMount(container_path="/data/tls/ca/ca.crt", host_path=str(_CA_CRT)),
    BindMount(
        container_path="/data/tls/server.crt", host_path=str(_SERVER_CRT)
    ),
    BindMount(
        container_path="/data/tls/server.key", host_path=str(_SERVER_KEY)
    ),
]


def _generate_test_matrix(
    extra_mounts: Optional[List[BindMount]] = None,
) -> List[ParameterSet]:
    params = []
    for ds_cont_param in CONTAINER_389DS_CONTAINERS:
        ds_cont = container_and_marks_from_pytest_param(ds_cont_param)[0]
        marks = ds_cont_param.marks
        ports = ds_cont.forwarded_ports
        mounts = (ds_cont.volume_mounts or []) + (extra_mounts or [])

        # add param to test as a root user
        params.append(
            pytest.param(
                DerivedContainer(
                    base=ds_cont,
                    forwarded_ports=ports,
                    volume_mounts=mounts if extra_mounts else None,
                )
                if extra_mounts
                else ds_cont,
                marks=marks,
            )
        )

        # add param to test as a non root user
        params.append(
            pytest.param(
                DerivedContainer(
                    base=ds_cont,
                    forwarded_ports=ports,
                    volume_mounts=mounts if extra_mounts else None,
                    extra_launch_args=(["--user", "dirsrv"]),
                ),
                marks=marks,
            )
        )

    return params


def _setup_instance(
    container_per_test: ContainerData, basedn: str = "dc=suse,dc=com"
) -> None:
    container_per_test.connection.check_output(
        f"dsconf localhost backend create --suffix {basedn} --be-name userroot --create-suffix --create-entries",
    )

    # Check a basic search
    container_per_test.connection.check_output(
        f"dsidm -b {basedn} localhost account list"
    )

    # set a dummy password on an account
    container_per_test.connection.check_output(
        f"dsidm -b {basedn} localhost account reset_password uid=demo_user,ou=people,{basedn} password",
    )

    # Unlock the account
    container_per_test.connection.check_output(
        f"dsidm -b {basedn} localhost account unlock uid=demo_user,ou=people,{basedn}",
    )


@pytest.mark.parametrize(
    "container_per_test",
    _generate_test_matrix(),
    indirect=["container_per_test"],
)
def test_ldapwhoami(
    container_per_test: ContainerData,
):
    basedn = "dc=suse,dc=com"
    _setup_instance(container_per_test, basedn)

    host_port = container_per_test.forwarded_ports[0].host_port
    if LOCALHOST.exists("ldapwhoami"):
        assert (
            LOCALHOST.check_output(
                f"ldapwhoami -H ldap://127.0.0.1:{host_port} -x -D 'uid=demo_user,ou=people,{basedn}' -w password",
            )
            == f"dn: uid=demo_user,ou=people,{basedn}"
        )


@pytest.mark.parametrize(
    "container_per_test",
    _generate_test_matrix(_CUSTOM_TLS_MOUNTS),
    indirect=["container_per_test"],
)
def test_custom_tls(
    container_per_test: ContainerData,
):
    basedn = "dc=suse,dc=com"
    _setup_instance(container_per_test, basedn)

    # Verify that the server certificate loaded into 389-ds matches our custom CA
    cert_info = container_per_test.connection.check_output(
        "dsctl localhost tls show-server-cert"
    )
    assert "Custom 389-ds CA" in cert_info

    host_port = container_per_test.forwarded_ports[0].host_port
    if LOCALHOST.exists("ldapwhoami"):
        assert (
            LOCALHOST.check_output(
                f"LDAPTLS_CACERT={_CA_CRT} ldapwhoami -ZZ -H ldap://127.0.0.1:{host_port} -x -D 'uid=demo_user,ou=people,{basedn}' -w password",
            )
            == f"dn: uid=demo_user,ou=people,{basedn}"
        )
