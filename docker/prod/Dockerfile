# Use the official Python image as the base image
FROM python:3.10.7-slim-buster

# Set environment variables for Flask and Nginx
ENV FLASK_APP=app.py
ENV FLASK_RUN_HOST=0.0.0.0
ENV FLASK_RUN_PORT=5000

# Install system dependencies
RUN apt-get update && apt-get install -y \
    nginx \
    && rm -rf /var/lib/apt/lists/*

# Set up Nginx
COPY nginx.conf /etc/nginx/sites-available/default

# Install Python dependencies
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Copy the Flask project code into the container
COPY . /app
WORKDIR /app

# Expose the Flask port
EXPOSE 5000

# Start Nginx and run the Flask application
CMD service nginx start && flask run