from flask import Flask, render_template, redirect, url_for, request

app = Flask(__name__)

@app.route("/")
def main_page():
    return render_template('index.html', folders=get_folders())

@app.route("/<name_folder>/remove", methods=['GET'])
def remove(name_folder):
    print(name_folder)
    with open("config.txt", "r+") as f:
        d = f.readlines()
        f.seek(0)
        for i in d:
            if i != name_folder:
                f.write(i)
        f.truncate()
    return redirect(url_for('main_page'))

@app.route("/add", methods=['GET'])
def add():
    # TODO: fix bug: can add duplicata
    new_folder = request.args.get('new_folder')
    with open("config.txt", "r+") as f:
        d = f.readlines()
        print(d)
        if new_folder not in d:
            print("OK")
            f.write(new_folder)
            f.write("\n")
        else:
            print("already in")    
    return redirect(url_for('main_page'))

def get_folders():    
    with open("config.txt", "r") as f:
        d = f.readlines()
        lists_folder = []
        for i in d:
            lists_folder.append(i)
    return lists_folder 

@app.route("/generate", methods=['POST'])
def generate():
    folders = request.form.getlist('folder')
    scri = script(folders)
    return render_template('gen_script.html', script=scri)


def script(folders):
    script = ""
    
    for folder in folders:
        script += f"cp -r ~/../../mnt/HD/HD_a2/{folder} cheminVersDisqueDur/date && \\\n"
        script += f"echo >> cheminVersDisqueDur/backup_history.txt"

    return script

# from app import app
# from livereload import Server

# if __name__ == '__main__':
#     server = Server(app.wsgi_app)
#     server.serve()
#     print("TEST")