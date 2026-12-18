FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE_URL=sqlite:////tmp/simupatient.db APP_ROLE=learner STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt google-cloud-firestore==2.21.0 && useradd -m simulator
COPY . .
USER simulator
CMD ["sh","-c","exec streamlit run streamlit_app.py --server.headless=true --server.address=0.0.0.0 --server.port=${PORT:-8080}"]
