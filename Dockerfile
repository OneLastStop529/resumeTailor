FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY resume_tailor ./resume_tailor
RUN pip install --no-cache-dir '.[providers]'
COPY bin ./bin
ENTRYPOINT ["resume-tailor"]
CMD ["--help"]
