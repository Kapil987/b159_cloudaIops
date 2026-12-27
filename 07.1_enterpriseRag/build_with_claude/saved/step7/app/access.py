"""Who may read what. The folder name of a document says who it is for."""

CAN_READ = {
    "public": ["public"],
    "staff": ["public", "staff"],
    "manager": ["public", "staff", "manager"],
}
