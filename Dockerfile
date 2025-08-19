FROM python:3.11

RUN mkdir /app

WORKDIR /app

# Set environment variables 
# Prevents Python from writing pyc files to disk
ENV PYTHONDONTWRITEBYTECODE=1
#Prevents Python from buffering stdout and stderr
ENV PYTHONUNBUFFERED=1 

# Upgrade pip
RUN pip install --upgrade pip 

# Copy the Django project  and install dependencies
COPY pyproject.toml  /app/

# run this command to install all dependencies 
RUN pip install --no-cache-dir poetry

# Copy the Django project to the container
COPY . /app/

RUN poetry install

# Expose the Django port
EXPOSE 8000

# Run Django’s development server
CMD ["poetry", "run", "python", "src/manage.py", "runserver", "0.0.0.0:8000"]