import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from ingestion.replay import replay_single_batch, load_config

# Konfiguracja czytelnych logów
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s"
)
logger = logging.getLogger(__name__)


def start_scheduler() -> None:
    """Inicjalizuje i uruchamia harmonogram symulacji strumienia opinii."""
    # 1. Odczytujemy interwał z pliku konfiguracyjnego YAML
    config = load_config()
    interval_seconds = config["simulation"].get("interval_seconds", 5)

    # 2. Tworzymy instancję BlockingScheduler (działa w wątku głównym)
    scheduler = BlockingScheduler()

    # 3. Rejestrujemy zadanie (Job)
    scheduler.add_job(
        func=replay_single_batch,
        trigger="interval",
        seconds=interval_seconds,
        id="stream_replay_job",
        name="Symulacja strumienia recenzji",
        replace_existing=True,
        max_instances=1  # Zabezpieczenie: jeśli poprzednie zadanie jeszcze trwa, nie uruchamiaj drugiego równolegle
    )

    logger.info("=" * 60)
    logger.info(f" Uruchomiono symulator strumienia recenzji")
    logger.info(f" Częstotliwość: co {interval_seconds} sekund")
    logger.info(" Wciśnij Ctrl+C, aby bezpiecznie zatrzymać symulację.")
    logger.info("=" * 60)

    try:
        # 4. Blokujący start pętli harmonogramu
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Otrzymano sygnał zatrzymania. Zamykanie harmonogramu...")
        scheduler.shutdown(wait=False)
        logger.info("Harmonogram został poprawnie zatrzymany.")


if __name__ == "__main__":
    start_scheduler()