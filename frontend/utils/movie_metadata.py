
from pathlib import Path

POSTER_DIR = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "posters"
)

MOVIE_METADATA = {

    "Interstellar": {
        "genre": "Sci-fi",
        "language": "English",
        "duration": "169 min",
        "poster": "interstellar.jpg"
    },

    "Inception": {
        "genre": "Thriller",
        "language": "English",
        "duration": "148 min",
        "poster": "inception.jpg"
    },

    "3 Idiots": {
        "genre": "Comedy",
        "language": "Hindi",
        "duration": "170 min",
        "poster": "3idiots.jpg"
    },

    "Oppenheimer": {
        "genre": "Drama",
        "language": "English",
        "duration": "180 min",
        "poster": "oppenheimer.jpg"
    },

    "Jawan": {
        "genre": "Action",
        "language": "Hindi",
        "duration": "169 min",
        "poster": "jawan.jpg"
    },

    "Dune: Part Two": {
        "genre": "Sci-fi",
        "language": "English",
        "duration": "166 min",
        "poster": "dune2.jpg"
    }
}

def get_movie_metadata(movie_name):

    return MOVIE_METADATA.get(
        movie_name,
        {
            "genre": "General",
            "language": "Not specified",
            "duration": "Not specified",
            "poster": None
        }
    )

def get_poster_path(movie_name):

    metadata = get_movie_metadata(movie_name)

    poster = metadata.get("poster")

    if poster:

        path = POSTER_DIR / poster

        if path.exists():
            return str(path)

    return None