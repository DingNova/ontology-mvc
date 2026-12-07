import pytest

from mvc.alignment.access_control import SemanticAccessControl
from mvc.onto import OntologyStore


@pytest.fixture(scope="session")
def store():
    return OntologyStore()


@pytest.fixture(scope="session")
def acl(store):
    return SemanticAccessControl.from_graph(store.graph)


@pytest.fixture(scope="session")
def verified():
    from mvc.validation import VerificationPipeline
    return VerificationPipeline().run()


@pytest.fixture(scope="session")
def report_result():
    """完整跑一遍构建链，供治理/门禁测试读取最新证据。"""
    from mvc.cli import _full_chain
    return _full_chain()["governance"]
