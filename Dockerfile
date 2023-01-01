FROM python:3.10.7-slim
WORKDIR /app
COPY . /app
RUN apt-get update && \
    apt-get install -y build-essential apt-utils && \
    apt-get install -y curl && \
    apt install -y snapd

# RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh && \
    # source $HOME/.cargo/env && \
    # export PATH="$HOME/.cargo/bin:$PATH" && \
    # rustup update
RUN snap install rustup --classic

RUN pip install -r requirements.txt


ENV PYTHONUNBUFFERED 1
# CMD ["flask", "run", "--host=0.0.0.0"]
CMD python app.py
