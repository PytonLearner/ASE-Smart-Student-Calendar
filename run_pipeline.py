"""
Rulează tot proiectul cap-coadă, local:

    python run_pipeline.py              # date + curățare + EDA + modele
    python run_pipeline.py --data-only  # doar F3 (date, curățare, seturi, EDA)

Ordinea respectă fluxul din convenția tehnică:
referință -> evenimente oficiale -> evenimente academice -> evenimente personale/extracurriculare
-> centralizare și curățare -> seturi SV/KM -> dicționar -> EDA -> SV -> KM
"""
import argparse
import time

from scripts import (build_data_dictionary, build_ml_datasets, build_official_events, build_reference_data,
                     eda, generate_academic_events, generate_personal_extracurricular_events, merge_and_clean)

STEPS = [
    ("Persoana 1: structura academică", build_reference_data.build),
    ("Persoana 1: evenimente oficiale ASE", build_official_events.build),
    ("Persoana 2: 500 evenimente academice", generate_academic_events.generate),
    ("Persoana 3: evenimente personale și extracurriculare", generate_personal_extracurricular_events.generate),
    ("Persoana 2: centralizare și curățare", merge_and_clean.merge_and_clean),
    ("Persoana 2: set SV", build_ml_datasets.build_classification_dataset),
    ("Persoana 2: set KM", build_ml_datasets.build_clustering_dataset),
    ("Echipa: dicționar de date", build_data_dictionary.build),
    ("Persoana 2: analiza exploratorie", eda.run),
]


def model_steps():
    from ai_models import classification, clustering
    return [("Persoana 2: SV - clasificare", classification.run_experiments),
            ("Persoana 2: KM - clusterizare", clustering.run_experiments)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-only", action="store_true", help="rulează doar pașii de date (F3)")
    args = parser.parse_args()
    steps = STEPS + ([] if args.data_only else model_steps())
    start = time.perf_counter()
    for i, (name, step) in enumerate(steps, start=1):
        print(f"\n=== [{i}/{len(steps)}] {name}")
        step()
    print(f"\nGata în {time.perf_counter() - start:.1f} s. Pornește aplicația: streamlit run web_app/app.py")


if __name__ == "__main__":
    main()