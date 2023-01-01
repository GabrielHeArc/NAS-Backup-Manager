FROM python:3.10.5-slim
WORKDIR /app
COPY . /app
RUN apt-get update && \
    apt-get install -y build-essential

RUN yes 1 | curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh && \
    source $HOME/.cargo/env && \
    export PATH="$HOME/.cargo/bin:$PATH" && \
    rustup update

RUN pip install -r requirements.txt


ENV PYTHONUNBUFFERED 1
# CMD ["flask", "run", "--host=0.0.0.0"]
CMD python app.py
