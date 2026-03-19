from .desktopgames import DesktopGamesScraper
from .gameland import GamelandScraper
from .planeta import PlanetaScraper

SCRAPER_REGISTRY = {
    'planeta': PlanetaScraper,
    'desktopgames': DesktopGamesScraper,
    'gameland': GamelandScraper,
}
