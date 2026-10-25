from splent_io.splent_feature_legacy_urls.repositories import LegacyUrlsRepository
from splent_framework.services.BaseService import BaseService


class LegacyUrlsService(BaseService):
    def __init__(self):
        super().__init__(LegacyUrlsRepository())
