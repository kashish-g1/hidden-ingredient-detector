# Hidden Ingredient Detector

Upload a photo of a food label and see which ingredients are sugars, including the ones listed under less familiar names, and where they appear in the list.

**Status:** in development. The first version is a web app for English labels.

## Run it with Docker

With [Docker](https://docs.docker.com/get-started/get-docker/) installed, two commands start the whole app:

```sh
docker build --tag detector .
docker run --publish 8000:8000 detector
```

Then open http://localhost:8000. The app needs about 1 GB of memory.
