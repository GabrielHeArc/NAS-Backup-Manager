from cgitb import text
from tkinter import END, Button, Entry, Frame, Label, Listbox, Text, Tk
from turtle import bgcolor
from app import add_folder, read_folder_list, remove_folder
from component import Component

root = Tk()
root.title("Backup Manager")  # We will make the title of our app
root.geometry("700x700")  # Geometry of the window

label = Label(root, text="Nom du dossier à ajouter")
label.grid(row=0, column=0)

add_folder_text = Text(root, bg="white", height=1, width=12)
add_folder_text.grid(row=0, column=1, padx=30, pady=12)

add_folder_button = Button(root, text="Ajouter", command=lambda: add_folder(add_folder_text.get("1.0", END)))
add_folder_button.grid(row=0, column=2)

# ---------------------------

frame = Frame(root, background="red")
frame.grid(row=1, column=0, columnspan=5)


# frame2 = Frame(frame1, bg="red", width=500, height=400)
# frame2.grid(row=1, column=1)

list_folders = read_folder_list()
x = 1
for i in list_folders:
    c = Component(frame, i, x)
    c.grid(row=x, column=0)
    x+=1

root.mainloop()