import shutil
import sysconfig
from pathlib import Path

BUNDLED_SKILLS = ("lenny-course", "lenny-design", "lenny-understand")

SKILLS = Path(__file__).resolve().parents[3] / ".agents" / "skills"
if not (SKILLS / "lenny-course").is_dir():
    SKILLS = Path(sysconfig.get_path("data"))


def init(directory: Path) -> None:
    (directory / ".lenny").mkdir(exist_ok=True)

    skills = directory / ".agents" / "skills"
    skills.mkdir(parents=True, exist_ok=True)

    for name in BUNDLED_SKILLS:
        source = SKILLS / name
        destination = skills / name
        if destination.parent.resolve() / destination.name == source.resolve():
            continue
        if destination.is_symlink() or destination.is_file():
            destination.unlink()
        elif destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(source, destination)
