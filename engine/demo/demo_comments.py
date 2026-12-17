from extensions import db
from models.comment import Comment


DEMO_COMMENTS = [
    {
        "title": "Prelijepa priroda",
        "text": (
            "Odlican izbor za vikend u prirodi. "
            "Opis rute djeluje veoma korisno."
        ),
    },
    {
        "title": "Odlicna preporuka",
        "text": (
            "Staza izgleda zanimljivo. "
            "Planiram je dodati u omiljene."
        ),
    },
    {
        "title": "Korisne informacije",
        "text": (
            "Posebno mi znace informacije "
            "o opremi i trajanju staze."
        ),
    },
    {
        "title": "Plan za naredni izlet",
        "text": (
            "Ova ruta izgleda kao dobar izbor "
            "za organizovani grupni izlet."
        ),
    },
    {
        "title": "Lijepo predstavljena ruta",
        "text": (
            "Fotografija i opis daju dobru "
            "predstavu o planinarskoj stazi."
        ),
    },
    {
        "title": "Zanimljiva destinacija",
        "text": (
            "Vrijedi razmotriti ovu stazu "
            "prilikom planiranja putovanja."
        ),
    },
]


def add_demo_comment(user, trail, title, text):

    if user.role not in ("hiker", "author"):
        return False

    if trail.author_id == user.id:
        return False

    if not isinstance(title, str):
        raise ValueError("Invalid comment title.")

    if not isinstance(text, str):
        raise ValueError("Invalid comment text.")

    title = title.strip()
    text = text.strip()

    if not title or len(title) > 150:
        raise ValueError("Invalid comment title.")

    if not text or len(text) > 5000:
        raise ValueError("Invalid comment text.")

    existing = Comment.query.filter_by(
        user_id=user.id,
        trail_id=trail.id,
        title=title,
        text=text,
    ).first()

    if existing is not None:
        return False

    comment = Comment(
        user_id=user.id,
        trail_id=trail.id,
        title=title,
        text=text,
    )

    db.session.add(comment)
    db.session.flush()

    return True


def seed_comments(users, trails):

    hikers = [
        users[email]
        for email in (
            "demo-hiker1@example.com",
            "demo-hiker2@example.com",
        )
        if email in users
    ]

    if not hikers:
        return 0

    created = 0

    for index, trail in enumerate(trails):

        user = hikers[index % len(hikers)]

        data = DEMO_COMMENTS[
            index % len(DEMO_COMMENTS)
        ]

        if add_demo_comment(
            user,
            trail,
            data["title"],
            data["text"],
        ):

            created += 1

            print(
                f"[CREATED] Comment: "
                f"{user.email} -> {trail.name}"
            )

    return created