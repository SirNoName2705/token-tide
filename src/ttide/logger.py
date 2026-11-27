import logging

logger = logging.getLogger("ttide")


def setup(directory):
    directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=directory / "ttide.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
