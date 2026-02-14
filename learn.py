from pathlib import Path
import typer
app = typer.Typer()

@app.command("dir")
def cwd(dir: Path = typer.Option(Path.cwd(), "--dir", "-d")):
    for child in dir.iterdir():
        print(child.name)

@app.command("string")
def nocwd(string: str = typer.Option(...)):
    print(string)

if __name__=="__main__":
    app()











