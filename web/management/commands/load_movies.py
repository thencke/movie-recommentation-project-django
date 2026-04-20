import re
from django.core.management import BaseCommand
import csv

from web.models import Movie


class Command(BaseCommand):
    help = "Import movies from a CSV file into the database"

    def handle(self, *args, **options):
        with open("web/movies.csv", "r") as csvfile:
            columns = (
                "image_url", "rank", "name", "year", "rating", "genre", "certificate", "run_time", "tagline", "budget", "box_office", "casts", "directors", "writers"
            )
            for i, line in enumerate(csv.DictReader(csvfile, columns)):
                if i == 0:
                    continue
                
                # Clean excessive number of casts per movie, limit to 3 casts
                if line["casts"]:
                    casts = [cast.strip() for cast in line["casts"].split(",")]
                    line["casts"] = ", ".join(casts[:3])  # Keep only the first 3 casts

                Movie.objects.create(
                    image_url=line["image_url"],
                    rank=line["rank"],
                    name=line["name"],
                    year=line["year"],
                    rating=line["rating"],
                    genre=line["genre"],
                    classification=line["certificate"],
                    run_time=line["run_time"],
                    tagline=line["tagline"],
                    budget=re.sub(r"\D", "", line["budget"]) or 0,
                    box_office=re.sub(r"\D", "", line["budget"]) or 0,
                    casts=line["casts"],
                    directors=line["directors"],
                    writers=line["writers"],
                )
                self.stdout.write(
                    self.style.SUCCESS(line["name"] + " imported successfully")
                )


