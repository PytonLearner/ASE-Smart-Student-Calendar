"""
PERSOANA 1 - structura academică CSIE (date de referință sintetice).

Generează: specializations, cohorts, series, groups, students, teachers,
subjects, teacher_assignments (data/reference/*.csv).

Versiune funcțională, ca proiectul să ruleze cap-coadă. Persoana 1 o poate
înlocui cu varianta proprie, cu condiția să păstreze aceleași coloane.
"""
import random
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import settings  # noqa: E402
from config.calendar_utils import write_csv  # noqa: E402


def build():
    rng = random.Random(settings.SEED)
    specializations, cohorts, series, groups, students, subjects = [], [], [], [], [], []
    student_counter = 1

    for spec_id, spec in settings.SPECIALIZATIONS.items():
        specializations.append({"specialization_id": spec_id, "name": spec["name"]})
        for year in spec["years"]:
            cohort_id = f"{spec_id}_{year}"
            cohorts.append({"cohort_id": cohort_id, "specialization_id": spec_id, "year": year})

            for letter in settings.SERIES_LETTERS:
                series_id = f"SR_{spec_id}_{year}_{letter}"
                series.append({"series_id": series_id, "cohort_id": cohort_id})
                for nr in range(1, settings.GROUPS_PER_SERIES + 1):
                    group_id = f"GR_{spec_id}_{year}_{letter}_{nr:02d}"
                    groups.append({"group_id": group_id, "series_id": series_id})
                    for _ in range(settings.STUDENTS_PER_GROUP):
                        students.append({"student_id": f"ST_{student_counter:04d}", "group_id": group_id})
                        student_counter += 1

            for semester, names in settings.SUBJECT_CATALOG[(spec_id, year)].items():
                for nr, name in enumerate(names, start=1):
                    subjects.append({
                        "subject_id": f"SUB_{spec_id}_{year}_{semester}_{nr:02d}",
                        "name": name,
                        "cohort_id": cohort_id,
                        "semester": semester,
                        "assessment_type": "verificare" if name in settings.VERIFICATION_SUBJECTS else "examen",
                    })

    teachers = [{"teacher_id": f"TE_{i:04d}", "display_name": f"Cadru didactic {i:02d}"}
                for i in range(1, settings.N_TEACHERS + 1)]

    # Fiecare disciplină primește un titular; distribuția e echilibrată (aprox. 4 discipline/profesor)
    teacher_ids = [t["teacher_id"] for t in teachers]
    shuffled_subjects = subjects[:]
    rng.shuffle(shuffled_subjects)
    teacher_assignments = []
    for i, subject in enumerate(shuffled_subjects):
        teacher_assignments.append({
            "teacher_id": teacher_ids[i % len(teacher_ids)],
            "subject_id": subject["subject_id"],
            "target_type": "cohort",
            "target_id": subject["cohort_id"],
        })
    teacher_assignments.sort(key=lambda r: r["subject_id"])

    tables = {
        "specializations": specializations,
        "cohorts": cohorts,
        "series": series,
        "groups": groups,
        "students": students,
        "teachers": teachers,
        "subjects": subjects,
        "teacher_assignments": teacher_assignments,
    }
    for name, rows in tables.items():
        write_csv(pd.DataFrame(rows), settings.REFERENCE_DIR / f"{name}.csv")

    print(f"[referință] {len(specializations)} specializări, {len(cohorts)} specializare-an, "
          f"{len(series)} serii, {len(groups)} grupe, {len(students)} studenți, "
          f"{len(teachers)} profesori, {len(subjects)} discipline")
    return tables


if __name__ == "__main__":
    build()