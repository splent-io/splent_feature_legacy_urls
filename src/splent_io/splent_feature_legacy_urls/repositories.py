from splent_io.splent_feature_legacy_urls.models import LegacyUrls
from splent_framework.repositories.BaseRepository import BaseRepository


class LegacyUrlsRepository(BaseRepository):
    def __init__(self):
        super().__init__(LegacyUrls)
