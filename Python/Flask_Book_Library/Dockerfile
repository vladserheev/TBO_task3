# Używamy oficjalnego obrazu Pythona
FROM python:3.9-slim

# Ustawiamy katalog roboczy w kontenerze
WORKDIR /app

# Kopiujemy pliki projektu do kontenera
COPY . .
ENV FLASK_ENV=development
ENV PASSWORD=1qaz@WSX
# Dłuższy limit czasu dla pip (wolne łącze z PyPI); ARG działa tylko w trakcie budowania
ARG PIP_DEFAULT_TIMEOUT=120
# Instalujemy zależności
RUN pip install --no-cache-dir -r requirements.txt

# Uruchamiamy testy jednostkowe PRZED zbudowaniem obrazu.
# pytest zwraca kod różny od 0, gdy choć jeden test się nie powiedzie,
# co przerywa polecenie "docker build" z błędem.
RUN pip install --no-cache-dir -r requirements-test.txt \
    && python -m pytest tests -v

# Ustawiamy zmienną środowiskową, aby Flask wiedział, jak uruchomić aplikację
ENV FLASK_APP=app.py
ENV FLASK_RUN_HOST=0.0.0.0

# Expose the port the app runs on
EXPOSE 5000

# Uruchamiamy aplikację
CMD ["flask", "run"]