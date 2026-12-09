"""Common data and container definitions for the BCI testsuite"""

import enum
import os
from datetime import timedelta
from itertools import chain
from itertools import product
from pathlib import Path
from typing import Iterable
from typing import Optional
from typing import Sequence
from typing import Tuple

from pytest_container import DerivedContainer
from pytest_container.container import ContainerVolume
from pytest_container.container import PortForwarding
from pytest_container.container import container_and_marks_from_pytest_param
from pytest_container.inspect import NetworkProtocol
from pytest_container.runtime import LOCALHOST

try:
    from typing import Literal
except ImportError:
    # typing.Literal is available on python3.8+
    # https://docs.python.org/3/library/typing.html#typing.Literal
    from typing_extensions import Literal

import pytest
from _pytest.mark.structures import MarkDecorator
from _pytest.mark.structures import ParameterSet

from bci_tester.runtime_choice import DOCKER_SELECTED
from bci_tester.util import get_repository_name
from bci_tester.util import get_spr_namespace
from bci_tester.util import get_spr_version
from bci_tester.util import is_spr

#: The operating system version as present in /etc/os-release & various other
#: places
OS_VERSION = os.getenv("OS_VERSION", "15.7")

# Allowed os versions for base (non lang/non-app) containers
ALLOWED_BASE_OS_VERSIONS = (
    "15.4",
    "15.5",
    "15.6",
    "15.7",
    "16.0",
    "16.1",
    "16.2",
    "tumbleweed",
)

# Allowed os versions for Language and Application containers
ALLOWED_NONBASE_OS_VERSIONS = (
    "15.6",
    "15.7",
    "15.7-spr",
    "15.7-spr1.0",
    "15.7-spr1.2",
    "15.7-spr1.3",
    "15.7-third-party",
    "16.0",
    "16.0-pc2025",
    "16.0-third-party",
    "16.1",
    "16.1-third-party",
    "16.2",
    "tumbleweed",
)

# Allowed os versions for SLE_BCI repo checks
ALLOWED_BCI_REPO_OS_VERSIONS = (
    "15.7",
    "15.7-spr",
    "15.7-spr1.0",
    "15.7-spr1.2",
    "15.7-spr1.3",
    "16.0",
    "16.1",
    "tumbleweed",
)

# Test Language and Application containers by default for these versions
_DEFAULT_NONBASE_SLE_VERSIONS = ("15.7", "16.1")

# Test Language and Application containers by default for these versions
_DEFAULT_NONBASE_OS_VERSIONS = ("15.7", "16.1", "tumbleweed")

# SLFO 16.0+ Test Language and Application containers by default for these versions
_DEFAULT_NONBASE_SLFOPLUS_VERSIONS = ("16.1", "tumbleweed")

# Test base containers by default for these versions
_DEFAULT_BASE_OS_VERSIONS = ("15.7", "16.0", "16.1", "16.2", "tumbleweed")

# List the released versions of SLE, used for supportability and EULA tests
RELEASED_SLE_VERSIONS = (
    "15.4",
    "15.5",
    "15.6",
    "15.7",
    "15.7-spr",
    "15.7-spr1.0",
    "15.7-spr1.2",
    "15.7-spr1.3",
    "15.7-third-party",
    "16.0",
    "16.0-third-party",
    "16.1",
    "16.1-third-party",
)

# List the LTSS versions of SLE
RELEASED_LTSS_VERSIONS = ("15.4", "15.5", "15.6")


#: directory of the SCC credentials stored by zypper
ZYPP_CREDENTIALS_DIR: str = "/etc/zypp/credentials.d"

assert sorted(ALLOWED_BASE_OS_VERSIONS) == list(ALLOWED_BASE_OS_VERSIONS), (
    f"list ALLOWED_BASE_OS_VERSIONS must be sorted, but got {ALLOWED_BASE_OS_VERSIONS}"
)

assert sorted(ALLOWED_NONBASE_OS_VERSIONS) == list(
    ALLOWED_NONBASE_OS_VERSIONS
), (
    f"list ALLOWED_NONBASE_OS_VERSIONS must be sorted, but got {ALLOWED_NONBASE_OS_VERSIONS}"
)

if not (
    OS_VERSION in ALLOWED_BASE_OS_VERSIONS
    or OS_VERSION in ALLOWED_NONBASE_OS_VERSIONS
):
    raise ValueError(
        f"Invalid OS_VERSION: {OS_VERSION}, allowed values are: "
        + ", ".join(
            set(ALLOWED_BASE_OS_VERSIONS).union(
                set(ALLOWED_NONBASE_OS_VERSIONS)
            )
        )
    )


if OS_VERSION == "tumbleweed":
    OS_MAJOR_VERSION = 17
    OS_SP_VERSION = 0
    OS_CONTAINER_TAG = "latest"
    APP_CONTAINER_PREFIX = SAC_CONTAINER_PREFIX = "opensuse"
    BCI_CONTAINER_PREFIX = "bci"
    OS_VERSION_ID = None

    #: The Tumbleweed pretty name (from /etc/os-release)
    OS_PRETTY_NAME = os.getenv(
        "OS_PRETTY_NAME",
        "openSUSE Tumbleweed",
    )
else:
    APP_CONTAINER_PREFIX = "suse"
    SAC_CONTAINER_PREFIX = "containers"
    BCI_CONTAINER_PREFIX = "bci"
    OS_CONTAINER_TAG = (
        OS_VERSION
        if OS_VERSION in RELEASED_SLE_VERSIONS
        else f"{OS_VERSION}beta"
    )
    OS_VERSION_ID = OS_VERSION.partition("-")[0]

    OS_MAJOR_VERSION, OS_SP_VERSION = (
        int(ver) for ver in OS_VERSION_ID.split(".")
    )

    #: The SLES 15 pretty name (from /etc/os-release)
    OS_PRETTY_NAME = os.getenv(
        "OS_PRETTY_NAME",
        (
            f"SUSE Linux Enterprise Server {OS_MAJOR_VERSION} SP{OS_SP_VERSION}"
            if OS_MAJOR_VERSION == 15
            else f"SUSE Linux Enterprise Server {OS_MAJOR_VERSION}.{OS_SP_VERSION}"
        ),
    )

    assert OS_MAJOR_VERSION in (15, 16), (
        "The tests are created for SLE 15 base images only, "
        f"but got a request for SLE {OS_MAJOR_VERSION}"
    )


#: value of the environment variable ``TARGET`` which defines whether we are
#: taking the images from OBS, IBS or the ``CR:ToTest`` project on IBS
TARGET = os.getenv("TARGET", "obs")

#: If no target is defined, then you have to supply your own registry BASEURL
#: via this variable instead
BASEURL = os.getenv("BASEURL")

if TARGET not in (
    "obs",
    "ibs",
    "ibs-cr",
    "dso",
    "factory-totest",
    "factory-arm-totest",
    "ibs-released",
):
    if BASEURL is None:
        raise ValueError(
            f"Unknown target {TARGET} specified and BASEURL is not set, cannot continue"
        )
    if BASEURL.endswith("/"):
        BASEURL = BASEURL[:-1]
else:
    if OS_VERSION in ("tumbleweed",) or OS_VERSION.startswith("16."):
        DISTNAME = OS_VERSION.partition("-")[0]
    else:
        DISTNAME = f"sle-{OS_MAJOR_VERSION}-sp{OS_SP_VERSION}"

    ibs_project: str = f"registry.suse.de/suse/{DISTNAME}/update/bci"
    obs_project: str = f"registry.opensuse.org/devel/bci/{DISTNAME}"
    ibs_released: str = "registry.suse.com"
    ibs_cr_project: str = f"registry.suse.de/suse/{DISTNAME}/update/cr/totest"
    obs_project: str = f"registry.opensuse.org/devel/bci/{DISTNAME}"
    if OS_VERSION == "16.0-pc2025":
        ibs_cr_project = "registry.suse.de/suse/slfo/products/publiccloud/toolchain/2025/totest"
    elif OS_VERSION in (
        "15.7-third-party",
        "16.0-third-party",
        "16.1-third-party",
    ):
        ibs_project = (
            f"registry.suse.de/product/suse-containers-thirdparty/{DISTNAME}"
        )
        ibs_cr_project = (
            f"registry.suse.de/product/suse-containers-thirdparty/{DISTNAME}/totest"
            if OS_VERSION == "15.7-third-party"
            else f"registry.suse.de/product/suse-containers-thirdparty/{DISTNAME}/test"
        )
    elif OS_VERSION.startswith("16"):
        ibs_cr_project = (
            f"registry.suse.de/suse/slfo/products/bci/{DISTNAME}/test"
        )
    elif is_spr():
        ibs_project = f"registry.suse.de/suse/{DISTNAME}/update/products/privateregistry{get_spr_namespace()}"
        ibs_cr_project = f"{ibs_project}/totest"
        obs_project = (
            f"registry.suse.de/devel/scc/privateregistry/{get_spr_version()}"
        )

    BASEURL = {
        "obs": obs_project,
        "factory-totest": "registry.opensuse.org/opensuse/factory/totest",
        "factory-arm-totest": "registry.opensuse.org/opensuse/factory/arm/totest",
        "ibs": ibs_project,
        "dso": "registry1.dso.mil/ironbank/suse",
        "ibs-cr": ibs_cr_project,
        "ibs-released": ibs_released,
    }[TARGET]


BCI_REPO_NAME = "repo-oss" if OS_VERSION == "tumbleweed" else "SLE_BCI"


def create_container_version_mark(
    available_versions: Iterable[str],
) -> MarkDecorator:
    """Creates a pytest mark for a container that is only available for a
    certain SLE version.

    Args:

    available_versions: iterable of versions for which this container is
        available. Each version must be in the form ``15.4`` for SLE 15 SP4
        and so on
    """
    for ver in available_versions:
        if ver.startswith("15") and ver[:2] == str(OS_MAJOR_VERSION):
            assert (
                ver[:2] == str(OS_MAJOR_VERSION)
                and len(ver.partition("-")[0].split(".")) == 2
                and int(ver.partition("-")[0].split(".")[1]) >= 3
            ), f"invalid version {ver} specified in {available_versions}"
    return pytest.mark.skipif(
        OS_VERSION not in available_versions,
        reason=f"This container is not available for {OS_VERSION}, only for "
        + ", ".join(available_versions),
    )


#: URL to the SLE_BCI repository
BCI_DEVEL_REPO = os.getenv("BCI_DEVEL_REPO")


if BCI_DEVEL_REPO is None:
    if OS_VERSION == "tumbleweed":
        BCI_DEVEL_REPO = "http://download.opensuse.org/tumbleweed/repo/oss/"
    else:
        # from SLE 15 SP6 onward we use the unauthenticated CDN
        CDN_PREFIX = (
            "public-dl"
            if OS_SP_VERSION >= 6 or OS_MAJOR_VERSION > 15
            else "updates"
        )
        if OS_MAJOR_VERSION > 15:
            BCI_DEVEL_REPO = f"https://{CDN_PREFIX}.suse.com/SUSE/Products/SLE-BCI/{OS_MAJOR_VERSION}.{OS_SP_VERSION}/{LOCALHOST.system_info.arch}/product/"
        else:
            BCI_DEVEL_REPO = f"https://{CDN_PREFIX}.suse.com/SUSE/Products/SLE-BCI/{OS_MAJOR_VERSION}-SP{OS_SP_VERSION}/{LOCALHOST.system_info.arch}/product/"
    _bci_replace_repo_containerfile = ""
else:
    BCI_REPO_PATH = f"/etc/zypp/repos.d/{BCI_REPO_NAME}.repo"
    bci_repo_replace = "${line/baseurl*/baseurl = " + BCI_DEVEL_REPO + "}"
    _bci_replace_repo_containerfile = f"""RUN if [ -e {BCI_REPO_PATH} ]; then \\
        while IFS= read -r line; do \\
            echo \"{bci_repo_replace}\" >> {BCI_REPO_PATH}.tmp; \\
        done < {BCI_REPO_PATH}; \\
        mv {BCI_REPO_PATH}.tmp {BCI_REPO_PATH}; \\
    fi"""

assert BCI_DEVEL_REPO, "BCI_DEVEL_REPO must be set at this point"

_IMAGE_TYPE_T = Literal["dockerfile", "kiwi"]


@enum.unique
class ImageType(enum.Enum):
    """BCI type enumeration defining to which BCI class this container image
    belongs. It primarily influences whether the image specific labels appear as
    ``com.suse.bci`` or ``com.suse.application``.

    """

    LANGUAGE_STACK = enum.auto()
    SAC_LANGUAGE_STACK = enum.auto()
    APPLICATION = enum.auto()
    SAC_APPLICATION = enum.auto()
    OS = enum.auto()
    OS_LTSS = enum.auto()
    THIRD_PARTY = enum.auto()

    def __str__(self) -> str:
        if self.value == ImageType.OS_LTSS:
            return "suse/ltss"
        if self.value == ImageType.APPLICATION.value:
            return "application"
        if self.value == ImageType.SAC_APPLICATION.value:
            return "application"
        if self.value == ImageType.THIRD_PARTY.value:
            return "third-party"

        return "bci"


def create_BCI(
    build_tag: str,
    image_type: _IMAGE_TYPE_T = "dockerfile",
    available_versions: Optional[Sequence[str]] = None,
    extra_marks: Optional[Sequence[MarkDecorator]] = None,
    bci_type: ImageType = ImageType.LANGUAGE_STACK,
    container_user: Optional[str] = None,
    **kwargs,
) -> ParameterSet:
    """Creates a DerivedContainer wrapped in a pytest.param for the BCI with the
    given ``build_tag``.

    Args:
        image_type: define whether this image is build from a :file:`Dockerfile`
            or :file:`kiwi.xml`

        build_tag: the main build tag set for this image (it can be found at the
            top of the :file:`Dockerfile` or :file:`kiwi.xml`)

        available_versions: an optional list of operating system versions, for
            which this container image is available. Use this for container
            images that were not part of older SLE releases.

        extra_marks: an optional sequence of marks that should be applied to
            this container image (e.g. to skip it on certain architectures)

        bci_type: Defines whether this is a language, application or OS
            container. Language and application containers are automatically
            restricted to the tumbleweed OS versions.

        **kwargs: additional keyword arguments are forwarded to the constructor
            of the :py:class:`~pytest_container.DerivedContainer`
    """
    marks = []
    if extra_marks:
        for m in extra_marks:
            marks.append(m)

    if bci_type in (ImageType.SAC_APPLICATION, ImageType.SAC_LANGUAGE_STACK):
        marks.append(
            pytest.mark.skipif(
                condition=LOCALHOST.system_info.arch
                not in ("x86_64", "aarch64"),
                reason="Application collection containers are only available for x86_64 and aarch64",
            )
        )

    # Ironbank currently has only the "bci-base" image and nothing else, so
    # skip all other tests
    if TARGET == "dso" and (
        bci_type != ImageType.OS or "bci-base" not in build_tag
    ):
        marks.append(
            pytest.mark.skip(
                reason="This container is not available on Ironbank",
            )
        )
    if bci_type not in (ImageType.OS, ImageType.OS_LTSS):
        if available_versions:
            for ver in available_versions:
                if ver not in ALLOWED_NONBASE_OS_VERSIONS:
                    raise ValueError(
                        f"Invalid os version for a language or application stack container: {ver}"
                    )
        else:
            available_versions = list(_DEFAULT_NONBASE_OS_VERSIONS)
    else:
        if available_versions:
            for ver in available_versions:
                if ver not in ALLOWED_BASE_OS_VERSIONS:
                    raise ValueError(
                        f"Invalid os version {ver} for base container: {build_tag}"
                    )
        else:
            available_versions = list(_DEFAULT_BASE_OS_VERSIONS)

    if available_versions and OS_VERSION not in available_versions:
        marks.append(create_container_version_mark(available_versions))

    # only try to grab the mark from the build tag for containers that are
    # available for this os version, otherwise we get bogus errors for missing
    # marks
    if OS_VERSION in (
        available_versions or list(_DEFAULT_NONBASE_OS_VERSIONS)
    ):
        if build_tag.startswith("third-party/nvidia/"):
            build_tag_base = build_tag.partition("/")[2].replace("/", "-")
        else:
            build_tag_base = build_tag.rpartition("/")[2]

        marks.append(pytest.mark.__getattr__(build_tag_base.replace(":", "_")))

    if TARGET == "manual":
        baseurl = os.getenv("CONTAINER_URL")
        if not baseurl:
            raise ValueError("Missing CONTAINER_URL for TARGET manual")
    elif OS_VERSION == "tumbleweed":
        if bci_type in (ImageType.APPLICATION, ImageType.SAC_APPLICATION):
            baseurl = f"{BASEURL}/{get_repository_name(image_type)}{build_tag}"
        else:
            baseurl = f"{BASEURL}/{get_repository_name(image_type)}opensuse/{build_tag}"
    else:
        baseurl = f"{BASEURL}/{get_repository_name(image_type)}{build_tag}"

    if bci_type == ImageType.OS_LTSS:
        containerfile = ""
    else:
        if container_user:
            containerfile = f"USER root\n{_bci_replace_repo_containerfile}\nUSER {container_user}"
        else:
            containerfile = _bci_replace_repo_containerfile

    if (
        "SCC_CREDENTIAL_USERNAME" in os.environ
        and "SCC_CREDENTIAL_PASSWORD" in os.environ
    ):
        kwargs.setdefault("extra_environment_variables", {})
        kwargs["extra_environment_variables"]["SCC_CREDENTIAL_USERNAME"] = (
            os.environ["SCC_CREDENTIAL_USERNAME"]
        )
        kwargs["extra_environment_variables"]["SCC_CREDENTIAL_PASSWORD"] = (
            os.environ["SCC_CREDENTIAL_PASSWORD"]
        )

    return pytest.param(
        DerivedContainer(
            base=baseurl,
            containerfile=containerfile,
            **kwargs,
        ),
        marks=marks,
        id=f"{build_tag} from {baseurl}",
    )


KIWI_CONTAINERS = [
    create_BCI(build_tag=f"bci/kiwi:{tag}", available_versions=(ver,))
    for ver, tag in (
        ("16.1", "10.2"),
        ("tumbleweed", "latest"),
    )
]

BASE_FIPS_CONTAINERS = []
LTSS_BASE_CONTAINERS = []
LTSS_BASE_FIPS_CONTAINERS = []

if OS_VERSION == "tumbleweed":
    BASE_CONTAINER = create_BCI(
        build_tag="tumbleweed:latest",
        image_type="kiwi",
        bci_type=ImageType.OS,
    )
    BASE_FIPS_CONTAINERS.append(
        create_BCI(
            build_tag=f"{BCI_CONTAINER_PREFIX}/bci-base-fips:{OS_CONTAINER_TAG}",
            bci_type=ImageType.OS,
            available_versions=["tumbleweed"],
        )
    )
else:
    BASE_CONTAINER = create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/bci-base:{OS_CONTAINER_TAG}",
        image_type="kiwi",
        bci_type=ImageType.OS,
    )
    if TARGET not in ("dso",):
        BASE_FIPS_CONTAINERS.append(
            create_BCI(
                build_tag=f"{BCI_CONTAINER_PREFIX}/bci-base-fips:{OS_CONTAINER_TAG}",
                bci_type=ImageType.OS,
                available_versions=[
                    ver
                    for ver in _DEFAULT_BASE_OS_VERSIONS
                    if ver not in ("15.5",)
                ],
            )
        )
    if TARGET in ("ibs", "ibs-cr", "ibs-released"):
        LTSS_BASE_CONTAINERS.extend(
            create_BCI(
                build_tag=f"{APP_CONTAINER_PREFIX}/ltss/sle{sp}/bci-base:{OS_CONTAINER_TAG}",
                available_versions=[sp],
                image_type="kiwi",
                extra_marks=[pytest.mark.__getattr__(f"bci-base_{sp}-ltss")],
                bci_type=ImageType.OS_LTSS,
            )
            for sp in ("15.4", "15.5", "15.6")
        )
        LTSS_BASE_FIPS_CONTAINERS.extend(
            create_BCI(
                build_tag=f"{APP_CONTAINER_PREFIX}/ltss/sle{sp}/bci-base-fips:{OS_CONTAINER_TAG}",
                available_versions=[sp],
                bci_type=ImageType.OS_LTSS,
            )
            for sp in ("15.4", "15.6")
        )

MINIMAL_CONTAINER = create_BCI(
    build_tag=f"{BCI_CONTAINER_PREFIX}/bci-minimal:{OS_CONTAINER_TAG}",
    image_type="kiwi",
    bci_type=ImageType.OS,
)
MICRO_CONTAINER = create_BCI(
    build_tag=f"{BCI_CONTAINER_PREFIX}/bci-micro:{OS_CONTAINER_TAG}",
    bci_type=ImageType.OS,
)
MICRO_FIPS_CONTAINER = create_BCI(
    build_tag=f"{BCI_CONTAINER_PREFIX}/bci-micro-fips:{OS_CONTAINER_TAG}",
    bci_type=ImageType.OS,
)

NANO_CONTAINER = create_BCI(
    build_tag=f"{BCI_CONTAINER_PREFIX}/bci-nano:{OS_CONTAINER_TAG}",
    bci_type=ImageType.OS,
    custom_entry_point="/usr/bin/pause",
)
BUSYBOX_CONTAINER = create_BCI(
    build_tag=f"{BCI_CONTAINER_PREFIX}/bci-busybox:{OS_CONTAINER_TAG}",
    custom_entry_point="/bin/sh",
    bci_type=ImageType.OS,
)

GOLANG_OLDOLDSTABLE_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/golang:oldoldstable",
        available_versions=["15.7"],
    )
]

GOLANG_UNSTABLE_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/golang:{golang_version}",
        extra_marks=[
            pytest.mark.__getattr__(f"golang_{golang_version}"),
            pytest.mark.skip(
                reason="There is no unstable golang at the moment"
            ),
        ],
        available_versions=["tumbleweed"],
    )
    for golang_version in ("unstable",)
]

GOLANG_OPENSSL_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/golang:{golang_version}",
        extra_marks=[pytest.mark.__getattr__(f"golang_{stability}")],
        available_versions=["15.7"],
    )
    for golang_version, stability in (
        ("oldstable-openssl", "oldstable"),
        ("stable-openssl", "stable"),
    )
]

GOLANG_CONTAINERS = (
    GOLANG_OLDOLDSTABLE_CONTAINERS
    + GOLANG_UNSTABLE_CONTAINERS
    + GOLANG_OPENSSL_CONTAINERS
    # this needs to be the last item in the list and it must be available for
    # all tested OSes, see test_multistage.py::test_dockerfile_build.
    + [
        create_BCI(
            build_tag=f"{BCI_CONTAINER_PREFIX}/golang:{stability}",
        )
        for stability in ("oldstable", "stable")
    ]
)

OPENJDK_11_CONTAINER = create_BCI(
    build_tag="bci/openjdk:11", available_versions=["tumbleweed"]
)
OPENJDK_DEVEL_11_CONTAINER = create_BCI(
    build_tag="bci/openjdk-devel:11",
    available_versions=["tumbleweed"],
    custom_entry_point="/bin/sh",
)
OPENJDK_17_CONTAINER = create_BCI(
    build_tag="bci/openjdk:17",
    available_versions=_DEFAULT_NONBASE_OS_VERSIONS,
)
OPENJDK_DEVEL_17_CONTAINER = create_BCI(
    build_tag="bci/openjdk-devel:17",
    available_versions=_DEFAULT_NONBASE_OS_VERSIONS,
    custom_entry_point="/bin/sh",
)
OPENJDK_21_CONTAINER = create_BCI(
    build_tag="bci/openjdk:21", available_versions=_DEFAULT_NONBASE_OS_VERSIONS
)
OPENJDK_DEVEL_21_CONTAINER = create_BCI(
    build_tag="bci/openjdk-devel:21",
    available_versions=_DEFAULT_NONBASE_OS_VERSIONS,
    custom_entry_point="/bin/sh",
)
OPENJDK_25_CONTAINER = create_BCI(
    build_tag="bci/openjdk:25",
    available_versions=_DEFAULT_NONBASE_OS_VERSIONS,
)
OPENJDK_25_MICRO_CONTAINER = create_BCI(
    build_tag="bci/openjdk:25-micro",
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)
OPENJDK_DEVEL_25_CONTAINER = create_BCI(
    build_tag="bci/openjdk-devel:25",
    available_versions=["15.7"],
)
OPENJDK_JDK_25_CONTAINER = create_BCI(
    build_tag="bci/openjdk-jdk:25",
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)
OPENJDK_27_CONTAINER = create_BCI(
    build_tag="bci/openjdk:27",
    available_versions=["tumbleweed"],
)
OPENJDK_27_MICRO_CONTAINER = create_BCI(
    build_tag="bci/openjdk:27-micro",
    available_versions=["tumbleweed"],
)
OPENJDK_JDK_27_CONTAINER = create_BCI(
    build_tag="bci/openjdk-jdk:27",
    available_versions=["tumbleweed"],
)


OPENJDK_CONTAINERS = [
    OPENJDK_11_CONTAINER,
    OPENJDK_17_CONTAINER,
    OPENJDK_21_CONTAINER,
    OPENJDK_25_CONTAINER,
    OPENJDK_27_CONTAINER,
]

OPENJDK_MICRO_CONTAINERS = [
    OPENJDK_25_MICRO_CONTAINER,
    OPENJDK_27_MICRO_CONTAINER,
]

OPENJDK_DEVEL_CONTAINERS = [
    OPENJDK_DEVEL_11_CONTAINER,
    OPENJDK_DEVEL_17_CONTAINER,
    OPENJDK_DEVEL_21_CONTAINER,
    OPENJDK_DEVEL_25_CONTAINER,
]

OPENJDK_JDK_CONTAINERS = [
    OPENJDK_JDK_25_CONTAINER,
    OPENJDK_JDK_27_CONTAINER,
]

NODEJS_BASE_CONTAINERS = [
    create_BCI(
        build_tag=f"bci/nodejs:{node_version}",
        available_versions=available_versions,
    )
    for node_version, available_versions in (
        (22, ("15.7",)),
        (24, _DEFAULT_NONBASE_SLFOPLUS_VERSIONS),
        (26, ["tumbleweed"]),
    )
]

NODEJS_MICRO_CONTAINERS = [
    create_BCI(
        build_tag=f"bci/nodejs:{node_version}-micro",
        available_versions=available_versions,
    )
    for node_version, available_versions in (
        (24, _DEFAULT_NONBASE_SLFOPLUS_VERSIONS),
        (26, ["tumbleweed"]),
    )
]

AMD_CONTAINERS = [
    create_BCI(
        build_tag=(
            f"third-party/amd/amdgpu-driver:sles-{os_ver}-{driver_ver}"
        ),
        available_versions=[f"{os_ver}-third-party"],
        custom_entry_point="/bin/sh",
    )
    for driver_ver, os_ver in (
        ("31.70", "16.0"),
        ("31.60", "16.0"),
        ("31.50", "16.0"),
        ("31.40.1", "16.0"),
        ("31.30", "16.0"),
        ("31.20", "16.0"),
        ("31.10", "16.0"),
        ("31.70", "15.7"),
        ("31.60", "15.7"),
        ("31.50", "15.7"),
        ("31.40.1", "15.7"),
        ("31.30", "15.7"),
        ("31.20", "15.7"),
        ("31.10", "15.7"),
        ("30.30.4", "15.7"),
        ("30.20.1", "15.7"),
    )
]

NVIDIA_CONTAINERS = [
    create_BCI(
        build_tag=(
            f"third-party/nvidia/driver:{driver_branch}-sles{os_ver}"
            if kernel_flavor == "default"
            else f"third-party/nvidia/driver:{driver_branch}-{kernel_flavor}-sles{os_ver}"
        ),
        available_versions=[f"{os_ver}-third-party"],
        custom_entry_point="/bin/sh",
        extra_marks=[
            pytest.mark.skipif(
                condition=LOCALHOST.system_info.arch != "aarch64",
                reason="64kb flavor is available only on aarch64",
            )
        ]
        if kernel_flavor in ["64kb", "nvidia64kb"]
        else [],
    )
    for driver_branch, kernel_flavor, os_ver in (
        ("620", "default", "16.1"),
        ("620", "64kb", "16.1"),
        ("620", "nvidia64kb", "16.1"),
        ("620", "default", "16.0"),
        ("620", "64kb", "16.0"),
        ("615", "default", "16.1"),
        ("615", "64kb", "16.1"),
        ("615", "nvidia64kb", "16.1"),
        ("615", "default", "16.0"),
        ("615", "64kb", "16.0"),
        ("615", "default", "15.7"),
        ("615", "64kb", "15.7"),
        ("610", "default", "16.0"),
        ("610", "64kb", "16.0"),
        ("610", "default", "15.7"),
        ("610", "64kb", "15.7"),
        ("595", "default", "16.0"),
        ("595", "64kb", "16.0"),
        ("595", "default", "15.7"),
        ("595", "64kb", "15.7"),
        ("590", "default", "15.7"),
        ("590", "64kb", "15.7"),
        ("580", "default", "15.7"),
        ("580", "64kb", "15.7"),
        ("575", "default", "15.7"),
        ("575", "64kb", "15.7"),
        ("570", "default", "15.7"),
        ("570", "64kb", "15.7"),
        ("550", "default", "15.7"),
        ("550", "64kb", "15.7"),
    )
]

PYTHON_BASE_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/python:{ver}-base",
        available_versions=versions,
    )
    for ver, versions in (
        ("3.13", ("tumbleweed", "16.1")),
        ("3.14", ("tumbleweed", "16.1")),
    )
]

PYTHON_WITH_PIPX_CONTAINERS = PYTHON_BASE_CONTAINERS + [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/python:{ver}",
        available_versions=versions,
    )
    for ver, versions in (("3.13", ("15.7",)),)
]

PYTHON_MICRO_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/python:{ver}-micro",
        available_versions=versions,
    )
    for ver, versions in (
        ("3.13", ("tumbleweed", "16.1")),
        ("3.14", ("tumbleweed", "16.1")),
    )
]

PYTHON_CONTAINERS = PYTHON_WITH_PIPX_CONTAINERS + [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/python:{ver}",
        available_versions=versions,
    )
    for ver, versions in (
        ("3.6", ("15.7",)),
        ("3.11", ("15.7", "tumbleweed")),
    )
]

RUBY_BASE_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/ruby:{ver}-base",
        available_versions=versions,
    )
    for ver, versions in (
        ("3.4", ("16.1",)),
        ("4.0", ("tumbleweed",)),
    )
]

RUBY_MICRO_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/ruby:{ver}-micro",
        available_versions=versions,
    )
    for ver, versions in (
        ("3.4", ("16.1",)),
        ("4.0", ("tumbleweed",)),
    )
]

RUBY_CONTAINERS = RUBY_BASE_CONTAINERS + [
    create_BCI(build_tag="bci/ruby:2.5", available_versions=("15.7",)),
    create_BCI(build_tag="bci/ruby:3.4", available_versions=("15.7",)),
]

_DOTNET_SKIP_ARCH_MARK = pytest.mark.skipif(
    LOCALHOST.system_info.arch not in ("aarch64", "x86_64"),
    reason="The .Net containers are only available on aarch64 and x86_64",
)

DOTNET_SDK_10_0_CONTAINER = create_BCI(
    build_tag="bci/dotnet-sdk:10.0",
    available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_SDK_11_0_CONTAINER = create_BCI(
    build_tag="bci/dotnet-sdk:11.0",
    available_versions=("16.1",),
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_ASPNET_10_0_CONTAINER = create_BCI(
    build_tag="bci/dotnet-aspnet:10.0",
    available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_ASPNET_10_0_MICRO_CONTAINER = create_BCI(
    build_tag="bci/dotnet-aspnet:10.0-micro",
    available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_ASPNET_11_0_CONTAINER = create_BCI(
    build_tag="bci/dotnet-aspnet:11.0",
    available_versions=("16.1",),
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_ASPNET_11_0_MICRO_CONTAINER = create_BCI(
    build_tag="bci/dotnet-aspnet:11.0-micro",
    available_versions=("16.1", "16.2"),
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_RUNTIME_10_0_CONTAINER = create_BCI(
    build_tag="bci/dotnet-runtime:10.0",
    available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_RUNTIME_10_0_MICRO_CONTAINER = create_BCI(
    build_tag="bci/dotnet-runtime:10.0-micro",
    available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_RUNTIME_11_0_CONTAINER = create_BCI(
    build_tag="bci/dotnet-runtime:11.0",
    available_versions=("16.1",),
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)
DOTNET_RUNTIME_11_0_MICRO_CONTAINER = create_BCI(
    build_tag="bci/dotnet-runtime:11.0-micro",
    available_versions=("16.1", "16.2"),
    extra_marks=(_DOTNET_SKIP_ARCH_MARK,),
)


RUST_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/rust:{rust_version}",
    )
    for rust_version in ("oldstable", "stable")
]

INIT_CONTAINER = create_BCI(
    build_tag=f"{BCI_CONTAINER_PREFIX}/bci-init:{OS_CONTAINER_TAG}",
    bci_type=ImageType.OS,
    healthcheck_timeout=timedelta(seconds=240),
    extra_marks=[
        pytest.mark.skipif(
            DOCKER_SELECTED,
            reason="only podman is supported, systemd is broken with docker.",
        )
    ],
)

PCP_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/pcp:{ver}",
        extra_marks=[
            pytest.mark.skipif(
                DOCKER_SELECTED, reason="only podman is supported"
            )
        ],
        forwarded_ports=[PortForwarding(container_port=44322)],
        available_versions=os_ver,
        healthcheck_timeout=timedelta(seconds=240),
        extra_launch_args=["--systemd", "always"],
        bci_type=ImageType.APPLICATION,
    )
    for ver, os_ver in (
        ("6", _DEFAULT_NONBASE_SLE_VERSIONS),
        ("6", ["tumbleweed"]),
    )
]

CONTAINER_389DS_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/389-ds:{ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_ver,
        healthcheck_timeout=timedelta(seconds=240),
        extra_environment_variables={"SUFFIX_NAME": "dc=example,dc=com"},
        forwarded_ports=[PortForwarding(container_port=3389)],
    )
    for ver, os_ver in (
        ("3.1", ("16.1",)),
        ("latest", ("tumbleweed",)),
    )
]


PHP_CLI_CONTAINERS = [
    create_BCI(build_tag="bci/php:8", available_versions=("15.7",)),
    create_BCI(
        build_tag="bci/php:8-base",
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
    ),
]

PHP_APACHE_CONTAINERS = [
    create_BCI(build_tag="bci/php-apache:8", available_versions=("15.7",)),
    create_BCI(
        build_tag="bci/php-apache:8-base",
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
    ),
]

PHP_FPM_CONTAINERS = [
    create_BCI(build_tag="bci/php-fpm:8", available_versions=("15.7",)),
    create_BCI(
        build_tag="bci/php-fpm:8-base",
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
    ),
]

PHP_MICRO_CLI_CONTAINERS = [
    create_BCI(
        build_tag="bci/php:8-micro",
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
    )
]
PHP_MICRO_APACHE_CONTAINERS = [
    create_BCI(
        build_tag="bci/php-apache:8-micro",
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
    )
]
PHP_MICRO_FPM_CONTAINERS = [
    create_BCI(
        build_tag="bci/php-fpm:8-micro",
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
    )
]

MARIADB_ROOT_PASSWORD = "'88tpw-n!t-s$$cr`t!"

_MARIADB_VERSION_OS_MATRIX: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("11.8", ("15.7",)),
    ("12.3", ("16.1",)),
    ("latest", ("tumbleweed",)),
)

MARIADB_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/mariadb:{mariadb_ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_versions,
        forwarded_ports=[PortForwarding(container_port=3306)],
        extra_environment_variables={
            "MARIADB_ROOT_PASSWORD": MARIADB_ROOT_PASSWORD
        },
    )
    for mariadb_ver, os_versions in _MARIADB_VERSION_OS_MATRIX
]

MARIADB_CLIENT_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/mariadb-client:{mariadb_client_ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_versions,
        custom_entry_point="/bin/sh",
    )
    for mariadb_client_ver, os_versions in _MARIADB_VERSION_OS_MATRIX
]

POSTFIX_CONTAINERS = [
    create_BCI(
        build_tag=f"{SAC_CONTAINER_PREFIX}/postfix:{postfix_ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_versions,
        forwarded_ports=[PortForwarding(container_port=25)],
        extra_environment_variables={"SERVER_HOSTNAME": "localhost"},
    )
    for postfix_ver, os_versions in (("latest", ["tumbleweed"]),)
]

POSTGRES_PASSWORD = "n0ts3cr3t"

POSTGRESQL_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/postgres:{pg_ver}{variant}",
        bci_type=ImageType.APPLICATION,
        available_versions=pg_versions,
        forwarded_ports=[PortForwarding(container_port=5432)],
        extra_environment_variables={"POSTGRES_PASSWORD": POSTGRES_PASSWORD},
        # https://github.com/SUSE/BCI-tests/issues/647
        healthcheck_timeout=(
            timedelta(minutes=6)
            if LOCALHOST.system_info.arch == "ppc64le"
            else None
        ),
    )
    for pg_ver, pg_versions in (
        (14, ["tumbleweed"]),
        (15, ["tumbleweed"]),
        (16, _DEFAULT_NONBASE_OS_VERSIONS),
        (17, _DEFAULT_NONBASE_OS_VERSIONS),
        (18, _DEFAULT_NONBASE_OS_VERSIONS),
    )
    for variant in ("", "-contrib")
]


_distribution_version = "latest"
if OS_VERSION in ("16.1",):
    _distribution_version = "3.1"

DISTRIBUTION_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/registry:{_distribution_version}",
    bci_type=ImageType.APPLICATION,
    forwarded_ports=[PortForwarding(container_port=5000)],
    volume_mounts=[ContainerVolume(container_path="/var/lib/docker-registry")],
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)

_git_app_version = "latest"
if OS_VERSION in ("16.1",):
    _git_app_version = "2.53"

GIT_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/git:{_git_app_version}",
    bci_type=ImageType.APPLICATION,
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)

_helm_app_version = "latest"
if OS_VERSION in ("16.1",):
    _helm_app_version = "4"

HELM_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/helm:{_helm_app_version}",
    bci_type=ImageType.APPLICATION,
    custom_entry_point="/bin/sh",
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)

_COSIGN_VERSION: str = "latest" if OS_VERSION == "tumbleweed" else "3"
COSIGN_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/cosign:{_COSIGN_VERSION}",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
        custom_entry_point="/usr/bin/pause",
    )
]

NGINX_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/nginx:{nginx_ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_versions,
        forwarded_ports=[
            PortForwarding(container_port=80),
            PortForwarding(container_port=8080),
        ],
    )
    for nginx_ver, os_versions in (
        ("latest", ("tumbleweed",)),
        ("1.27", ("16.1",)),
    )
]

KUBECTL_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kubectl:{kubectl_ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_versions,
        custom_entry_point="/bin/sh",
    )
    for kubectl_ver, os_versions in (
        ("oldstable", ("15.7",)),
        ("stable", ("15.7",)),
        ("1.34", ("tumbleweed",)),
        ("1.35", ("tumbleweed",)),
        ("1.36", ("tumbleweed",)),
        ("1.37", ("tumbleweed",)),
    )
]

KEA_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kea:{kea_ver}",
        bci_type=ImageType.APPLICATION,
        available_versions=os_versions,
    )
    for kea_ver, os_versions in (
        ("2.6", ("15.7",)),
        ("3.0", ("16.1",)),
        ("latest", ("tumbleweed",)),
    )
]

if OS_VERSION in ("16.2",):
    KERNEL_MODULE_CONTAINER = create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/bci-sle16-kernel-module-devel:{OS_CONTAINER_TAG}",
        available_versions=["16.2"],
        bci_type=ImageType.OS,
    )
elif OS_VERSION in ("16.1",):
    KERNEL_MODULE_CONTAINER = create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/bci-sle16-kernel-module-devel:{OS_CONTAINER_TAG}",
        available_versions=["16.1"],
        bci_type=ImageType.OS,
    )
elif OS_VERSION in ("16.0",):
    KERNEL_MODULE_CONTAINER = create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/bci-sle16-kernel-module-devel:{OS_CONTAINER_TAG}",
        available_versions=["16.0"],
        bci_type=ImageType.OS,
    )
else:
    KERNEL_MODULE_CONTAINER = create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/bci-sle15-kernel-module-devel:{OS_CONTAINER_TAG}",
        available_versions=("15.7",),
        bci_type=ImageType.OS,
    )

GCC_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/gcc:{gcc_version}",
        available_versions=os_versions,
    )
    for gcc_version, os_versions in (
        (13, ("tumbleweed",)),
        (14, ("tumbleweed",)),
        (15, ("16.1", "tumbleweed")),
        (16, ("16.1", "tumbleweed")),
    )
]

APACHE_TOMCAT_11_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/apache-tomcat:11-openjdk{openjdk_version}",
        bci_type=ImageType.APPLICATION,
        available_versions=("tumbleweed",),
        forwarded_ports=[PortForwarding(container_port=8080)],
    )
    for openjdk_version in (25, 21)
]

APACHE_TOMCAT_10_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/apache-tomcat:10.1-openjdk{openjdk_version}",
        bci_type=ImageType.APPLICATION,
        available_versions=("tumbleweed",),
        forwarded_ports=[PortForwarding(container_port=8080)],
    )
    for openjdk_version in (25, 21, 17)
]

APACHE_TOMCAT_9_CONTAINERS = [
    create_BCI(
        build_tag=f"{SAC_CONTAINER_PREFIX}/apache-tomcat:9-openjdk{openjdk_version}",
        bci_type=ImageType.APPLICATION,
        available_versions=("tumbleweed",),
        forwarded_ports=[PortForwarding(container_port=8080)],
    )
    for openjdk_version in (21, 17)
]

TOMCAT_CONTAINERS = [
    *APACHE_TOMCAT_9_CONTAINERS,
    *APACHE_TOMCAT_10_CONTAINERS,
    *APACHE_TOMCAT_11_CONTAINERS,
]

DOTNET_CONTAINERS = [
    DOTNET_SDK_10_0_CONTAINER,
    DOTNET_SDK_11_0_CONTAINER,
    DOTNET_ASPNET_10_0_CONTAINER,
    DOTNET_ASPNET_11_0_CONTAINER,
    DOTNET_RUNTIME_10_0_CONTAINER,
    DOTNET_RUNTIME_11_0_CONTAINER,
]

DOTNET_MICRO_CONTAINERS = [
    DOTNET_ASPNET_10_0_MICRO_CONTAINER,
    DOTNET_ASPNET_11_0_MICRO_CONTAINER,
    DOTNET_RUNTIME_10_0_MICRO_CONTAINER,
    DOTNET_RUNTIME_11_0_MICRO_CONTAINER,
]

SPACK_CONTAINERS = [
    create_BCI(
        build_tag=f"{BCI_CONTAINER_PREFIX}/spack:{tag}",
        available_versions=[f"{ver}"],
    )
    for ver, tag in (("15.7", "0.23"),)
]

PROMETHEUS_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/prometheus:{tag}",
        bci_type=ImageType.APPLICATION,
        forwarded_ports=[PortForwarding(container_port=9090)],
        available_versions=versions,
    )
    for tag, versions in (
        ("3", _DEFAULT_NONBASE_SLE_VERSIONS),
        ("3", ("tumbleweed",)),
    )
]

ALERTMANAGER_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/alertmanager:{tag}",
        bci_type=ImageType.APPLICATION,
        forwarded_ports=[PortForwarding(container_port=9093)],
        available_versions=versions,
    )
    for tag, versions in (
        ("0.28", ("15.7",)),
        ("latest", ("tumbleweed",)),
    )
]

BLACKBOX_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/blackbox_exporter:{tag}",
        bci_type=ImageType.APPLICATION,
        forwarded_ports=[PortForwarding(container_port=9115)],
        available_versions=versions,
    )
    for tag, versions in (
        ("0.26", ("15.7",)),
        ("latest", ("tumbleweed",)),
    )
]

GRAFANA_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/grafana:{tag}",
        bci_type=ImageType.APPLICATION,
        forwarded_ports=[PortForwarding(container_port=3000)],
        available_versions=versions,
    )
    for tag, versions in (
        ("12", ("15.7",)),
        ("latest", ("tumbleweed",)),
    )
]

STUNNEL_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/stunnel:5",
    bci_type=ImageType.APPLICATION,
    custom_entry_point="/bin/sh",
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)

RABBITMQ_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/rabbitmq:4",
    bci_type=ImageType.APPLICATION,
    custom_entry_point="/bin/sh",
    available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
)

VALKEY_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/valkey:{tag}",
        bci_type=ImageType.APPLICATION,
        available_versions=versions,
        forwarded_ports=[PortForwarding(container_port=6379)],
    )
    for versions, tag in (
        (("16.1",), "8.0"),
        (("tumbleweed",), "latest"),
    )
]


BIND_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/bind:9",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLFOPLUS_VERSIONS,
        forwarded_ports=[
            PortForwarding(container_port=53, protocol=NetworkProtocol.UDP)
        ],
    )
]

KIOSK_FIREFOX_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kiosk/firefox-esr:esr",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
        custom_entry_point="/bin/sh",
    )
]

KIOSK_PULSEAUDIO_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kiosk/pulseaudio:17",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
        custom_entry_point="/bin/sh",
    )
]

KIOSK_XORG_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kiosk/xorg:21",
        bci_type=ImageType.APPLICATION,
        available_versions=("15.7",),
        custom_entry_point="/bin/sh",
    )
]

KIOSK_XORG_CLIENT_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kiosk/xorg-client:21",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
        custom_entry_point="/bin/sh",
    )
]

KIOSK_X11VNC_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/kiosk/tigervnc-x11vnc:1",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
        custom_entry_point="/bin/sh",
    )
]

KIOSK_CONTAINERS = (
    KIOSK_FIREFOX_CONTAINERS
    + KIOSK_PULSEAUDIO_CONTAINERS
    + KIOSK_XORG_CONTAINERS
    + KIOSK_XORG_CLIENT_CONTAINERS
    + KIOSK_X11VNC_CONTAINERS
)

_SAMBA_VERSION_OS_MATRIX: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("4.21", ("15.7",)),
)

SAMBA_SERVER_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/samba-server:{tag}",
        bci_type=ImageType.APPLICATION,
        forwarded_ports=[PortForwarding(container_port=445)],
        available_versions=versions,
    )
    for tag, versions in _SAMBA_VERSION_OS_MATRIX
]

SAMBA_CLIENT_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/samba-client:{tag}",
        bci_type=ImageType.APPLICATION,
        available_versions=versions,
    )
    for tag, versions in _SAMBA_VERSION_OS_MATRIX
]

SAMBA_TOOLBOX_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/samba-toolbox:{tag}",
        bci_type=ImageType.APPLICATION,
        available_versions=versions,
    )
    for tag, versions in _SAMBA_VERSION_OS_MATRIX
]

SAMBA_CONTAINERS = (
    SAMBA_SERVER_CONTAINERS
    + SAMBA_CLIENT_CONTAINERS
    + SAMBA_TOOLBOX_CONTAINERS
)

_kubevirt_services = [
    f"virt-{service}"
    for service in (
        "api",
        "controller",
        "exportproxy",
        "exportserver",
        "handler",
        "launcher",
        "operator",
        "synchronization-controller",
    )
] + ["libguestfs-tools", "pr-helper", "sidecar-shim"]

KUBEVIRT_CONTAINERS = (
    [
        create_BCI(
            build_tag=(f"suse/sles/16.0/{service}:{kubevirt_version}"),
            bci_type=ImageType.APPLICATION,
            available_versions=("16.0",),
            custom_entry_point="/bin/sh",
        )
        for kubevirt_version, service in product(
            ("1.8", "1.9"),
            _kubevirt_services,
        )
    ]
    + [
        create_BCI(
            build_tag=(f"{APP_CONTAINER_PREFIX}/{service}:{kubevirt_version}"),
            bci_type=ImageType.APPLICATION,
            available_versions=("tumbleweed",),
            custom_entry_point="/bin/sh",
        )
        for kubevirt_version, service in product(
            ("1.8", "1.9"),
            _kubevirt_services,
        )
    ]
    + [
        create_BCI(
            build_tag=(f"suse/sles/16.0/{service}:{virt_template_version}"),
            bci_type=ImageType.APPLICATION,
            available_versions=("16.0",),
            custom_entry_point="/bin/sh",
        )
        for virt_template_version, service in product(
            ("0.2",),
            ("virt-template-apiserver", "virt-template-controller"),
        )
    ]
    + [
        create_BCI(
            build_tag=(
                f"{APP_CONTAINER_PREFIX}/{service}:{virt_template_version}"
            ),
            bci_type=ImageType.APPLICATION,
            available_versions=("tumbleweed",),
            custom_entry_point="/bin/sh",
        )
        for virt_template_version, service in product(
            ("0.2",),
            ("virt-template-apiserver", "virt-template-controller"),
        )
    ]
)


_cdi_services = (
    "apiserver",
    "cloner",
    "controller",
    "importer",
    "operator",
    "uploadproxy",
    "uploadserver",
)

KUBEVIRT_CDI_CONTAINERS = [
    create_BCI(
        build_tag=(f"suse/sles/16.0/cdi-{service}:{cdi_version}"),
        bci_type=ImageType.APPLICATION,
        available_versions=("16.0",),
        custom_entry_point="/bin/bash",
    )
    for cdi_version, service in product(("1.65", "1.66"), _cdi_services)
] + [
    create_BCI(
        build_tag=(f"{APP_CONTAINER_PREFIX}/cdi-{service}:{cdi_version}"),
        bci_type=ImageType.APPLICATION,
        available_versions=("tumbleweed",),
        custom_entry_point="/bin/bash",
    )
    for cdi_version, service in product(("1.65", "1.66"), _cdi_services)
]

SPR_CONTAINERS = [
    create_BCI(
        build_tag=f"private-registry{get_spr_namespace(os_version)}/harbor-{service}:latest",
        bci_type=ImageType.APPLICATION,
        available_versions=[os_version],
        custom_entry_point="/bin/sh" if service != "db" else "",
        extra_environment_variables=(
            {"POSTGRES_PASSWORD": POSTGRES_PASSWORD} if service == "db" else {}
        ),
    )
    for os_version, service in chain(
        product(
            (
                "15.7-spr",
                "15.7-spr1.0",
                "15.7-spr1.2",
                "15.7-spr1.3",
            ),
            (
                "core",
                "exporter",
                "jobservice",
                "portal",
                "registry",
                "registryctl",
                "trivy-adapter",
            ),
        ),
    )
]

RMT_CONTAINERS = [
    create_BCI(
        build_tag=f"{APP_CONTAINER_PREFIX}/rmt-server:3",
        bci_type=ImageType.APPLICATION,
        available_versions=_DEFAULT_NONBASE_SLE_VERSIONS,
        custom_entry_point="/bin/bash",
    ),
]

PC_AWS_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/public-cloud-toolchain/aws-toolchain-runtime-provider:latest",
    bci_type=ImageType.APPLICATION,
    available_versions=("16.0-pc2025",),
)

PC_AZ_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/public-cloud-toolchain/az-toolchain-runtime-provider:latest",
    bci_type=ImageType.APPLICATION,
    available_versions=("16.0-pc2025",),
)

PC_GCP_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER = create_BCI(
    build_tag=f"{APP_CONTAINER_PREFIX}/public-cloud-toolchain/google-toolchain-runtime-provider:latest",
    bci_type=ImageType.APPLICATION,
    available_versions=("16.0-pc2025",),
)


CONTAINERS_WITH_ZYPPER = (
    [
        BASE_CONTAINER,
        INIT_CONTAINER,
        KERNEL_MODULE_CONTAINER,
        PC_AWS_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER,
        PC_GCP_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER,
        PC_AZ_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER,
    ]
    + BASE_FIPS_CONTAINERS
    + GCC_CONTAINERS
    + GOLANG_CONTAINERS
    + KIWI_CONTAINERS
    + LTSS_BASE_CONTAINERS
    + LTSS_BASE_FIPS_CONTAINERS
    + NODEJS_BASE_CONTAINERS
    + OPENJDK_CONTAINERS
    + OPENJDK_DEVEL_CONTAINERS
    + OPENJDK_JDK_CONTAINERS
    + PHP_CLI_CONTAINERS
    + PHP_APACHE_CONTAINERS
    + PHP_FPM_CONTAINERS
    + PCP_CONTAINERS
    + PYTHON_CONTAINERS
    + RUBY_CONTAINERS
    + RUST_CONTAINERS
    + SPACK_CONTAINERS
    + (
        DOTNET_CONTAINERS
        if LOCALHOST.system_info.arch in ("aarch64", "x86_64")
        else []
    )
)

#: all containers with zypper and with the flag to launch them as root
CONTAINERS_WITH_ZYPPER_AS_ROOT = []
for param in CONTAINERS_WITH_ZYPPER:
    # only modify the user for containers where `USER` is explicitly set,
    # atm this is no container
    if param not in []:
        CONTAINERS_WITH_ZYPPER_AS_ROOT.append(param)
    else:
        ctr, marks = container_and_marks_from_pytest_param(param)
        CONTAINERS_WITH_ZYPPER_AS_ROOT.append(
            pytest.param(
                DerivedContainer(
                    base=ctr,
                    extra_launch_args=(
                        (ctr.extra_launch_args or []) + ["--user", "root"]
                    ),
                ),
                marks=marks,
            )
        )


CONTAINERS_WITHOUT_ZYPPER = [
    *ALERTMANAGER_CONTAINERS,
    *BIND_CONTAINERS,
    *BLACKBOX_CONTAINERS,
    BUSYBOX_CONTAINER,
    *CONTAINER_389DS_CONTAINERS,
    DISTRIBUTION_CONTAINER,
    GIT_CONTAINER,
    *GRAFANA_CONTAINERS,
    HELM_CONTAINER,
    *KEA_CONTAINERS,
    *KIOSK_FIREFOX_CONTAINERS,
    *KIOSK_XORG_CONTAINERS,
    *KIOSK_XORG_CLIENT_CONTAINERS,
    *KIOSK_PULSEAUDIO_CONTAINERS,
    *KIOSK_X11VNC_CONTAINERS,
    *KUBECTL_CONTAINERS,
    MICRO_CONTAINER,
    MICRO_FIPS_CONTAINER,
    MINIMAL_CONTAINER,
    *NGINX_CONTAINERS,
    *NODEJS_MICRO_CONTAINERS,
    *OPENJDK_MICRO_CONTAINERS,
    *PHP_MICRO_CLI_CONTAINERS,
    *PHP_MICRO_APACHE_CONTAINERS,
    *PHP_MICRO_FPM_CONTAINERS,
    *PYTHON_MICRO_CONTAINERS,
    *RUBY_MICRO_CONTAINERS,
    *POSTFIX_CONTAINERS,
    *TOMCAT_CONTAINERS,
    *POSTGRESQL_CONTAINERS,
    *MARIADB_CLIENT_CONTAINERS,
    *MARIADB_CONTAINERS,
    *PROMETHEUS_CONTAINERS,
    *SAMBA_CONTAINERS,
    STUNNEL_CONTAINER,
    RABBITMQ_CONTAINER,
    *VALKEY_CONTAINERS,
    *SPR_CONTAINERS,
    *KUBEVIRT_CONTAINERS,
    *KUBEVIRT_CDI_CONTAINERS,
    *AMD_CONTAINERS,
    *NVIDIA_CONTAINERS,
    *RMT_CONTAINERS,
] + (
    DOTNET_MICRO_CONTAINERS
    if LOCALHOST.system_info.arch in ("aarch64", "x86_64")
    else []
)


CONTAINERS_WITHOUT_SHELL = [NANO_CONTAINER, *COSIGN_CONTAINERS]


# can't use sets here, because the list contents are mutable :-(
for ctr_with_zypp in CONTAINERS_WITH_ZYPPER:
    assert ctr_with_zypp not in CONTAINERS_WITHOUT_SHELL, (
        f"Container '{ctr_with_zypp.id}' is both in CONTAINERS_WITH_ZYPPER and CONTAINERS_WITHOUT_SHELL"
    )
    assert ctr_with_zypp not in CONTAINERS_WITHOUT_ZYPPER, (
        f"Container '{ctr_with_zypp.id}' is both in CONTAINERS_WITH_ZYPPER and CONTAINERS_WITHOUT_ZYPPER"
    )

for ctr_without_zypp in CONTAINERS_WITHOUT_ZYPPER:
    assert ctr_without_zypp not in CONTAINERS_WITHOUT_SHELL, (
        f"Container '{ctr_without_zypp.id}' is both in CONTAINERS_WITHOUT_ZYPPER and CONTAINERS_WITHOUT_SHELL"
    )
    assert ctr_without_zypp not in CONTAINERS_WITH_ZYPPER, (
        f"Container '{ctr_without_zypp.id}' is both in CONTAINERS_WITH_ZYPPER and CONTAINERS_WITHOUT_ZYPPER"
    )

for ctr_without_shell in CONTAINERS_WITHOUT_SHELL:
    assert ctr_without_shell not in CONTAINERS_WITH_ZYPPER, (
        f"Container '{ctr_without_shell.id}' is both in CONTAINERS_WITH_ZYPPER and CONTAINERS_WITHOUT_SHELL"
    )
    assert ctr_without_shell not in CONTAINERS_WITHOUT_ZYPPER, (
        f"Container '{ctr_without_shell.id}' is both in CONTAINERS_WITHOUT_ZYPPER and CONTAINERS_WITHOUT_SHELL"
    )


#: Containers with L3 support
# Tumbleweed has no concept of l3 support
# 16.2 is not yet released, so no l3 support either
if OS_VERSION in (
    "tumbleweed",
    "16.2",
):
    L3_CONTAINERS = ()
else:
    L3_CONTAINERS = (
        [
            BASE_CONTAINER,
            BUSYBOX_CONTAINER,
            DISTRIBUTION_CONTAINER,
            GIT_CONTAINER,
            HELM_CONTAINER,
            INIT_CONTAINER,
            MICRO_CONTAINER,
            MICRO_FIPS_CONTAINER,
            MINIMAL_CONTAINER,
            NANO_CONTAINER,
            *PHP_APACHE_CONTAINERS,
            *PHP_CLI_CONTAINERS,
            *PHP_FPM_CONTAINERS,
            *PHP_MICRO_APACHE_CONTAINERS,
            *PHP_MICRO_CLI_CONTAINERS,
            *PHP_MICRO_FPM_CONTAINERS,
            PC_AWS_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER,
            PC_GCP_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER,
            PC_AZ_TOOLCHAIN_RUNTIME_PROVIDER_CONTAINER,
            STUNNEL_CONTAINER,
            RABBITMQ_CONTAINER,
        ]
        + BASE_FIPS_CONTAINERS
        + CONTAINER_389DS_CONTAINERS
        + COSIGN_CONTAINERS
        + GCC_CONTAINERS
        + GOLANG_CONTAINERS
        + KEA_CONTAINERS
        + KIOSK_CONTAINERS
        + KIWI_CONTAINERS
        + KUBECTL_CONTAINERS
        + KUBEVIRT_CONTAINERS
        + KUBEVIRT_CDI_CONTAINERS
        + LTSS_BASE_CONTAINERS
        + LTSS_BASE_FIPS_CONTAINERS
        + MARIADB_CLIENT_CONTAINERS
        + MARIADB_CONTAINERS
        + NGINX_CONTAINERS
        + NODEJS_BASE_CONTAINERS
        + NODEJS_MICRO_CONTAINERS
        + OPENJDK_CONTAINERS
        + OPENJDK_DEVEL_CONTAINERS
        + OPENJDK_JDK_CONTAINERS
        + OPENJDK_MICRO_CONTAINERS
        + PCP_CONTAINERS
        + PYTHON_CONTAINERS
        + PYTHON_MICRO_CONTAINERS
        + RMT_CONTAINERS
        + RUBY_CONTAINERS
        + RUBY_MICRO_CONTAINERS
        + RUST_CONTAINERS
        + SPACK_CONTAINERS
        + VALKEY_CONTAINERS
        + NVIDIA_CONTAINERS
        + AMD_CONTAINERS
    )

ACC_CONTAINERS = POSTGRESQL_CONTAINERS

L2_CONTAINERS = DOTNET_CONTAINERS + DOTNET_MICRO_CONTAINERS

#: Containers pulled from registry.suse.de
ALL_CONTAINERS = (
    CONTAINERS_WITH_ZYPPER
    + CONTAINERS_WITHOUT_ZYPPER
    + CONTAINERS_WITHOUT_SHELL
)


if __name__ == "__main__":
    from typing import Set

    import tomllib

    custom_markers: Set[str] = set(
        tomllib.loads(
            (Path(__file__).parent.parent / "pyproject.toml").read_text()
        )["tool"]["pytest"]["ini_options"]["markers"]
    )

    def has_true_skipif(param: ParameterSet) -> bool:
        """Check if a ParameterSet has a 'skipif' mark with a truthy condition.
        Returns:
            True if a 'skipif' mark with a truthy condition is found, False
            otherwise.
        """
        for mark in param.marks:
            if mark.name == "skipif" and mark.args and mark.args[0]:
                return True
        return False

    def has_xfail(param: ParameterSet) -> bool:
        for mark in param.marks:
            if mark.name == "xfail":
                return True
        return False

    for param in ALL_CONTAINERS:
        # don't check containers which are known broken or excluded
        if has_true_skipif(param) or has_xfail(param):
            continue

        ctr, marks = container_and_marks_from_pytest_param(param)
        for mark in marks or []:
            assert mark.name in custom_markers.union(
                {"xfail", "skipif", "skip"}
            ), (
                f"marker '{mark.name}' of '{ctr.get_base().baseurl}' not found in pyproject.toml"
            )
