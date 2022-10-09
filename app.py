# from gui import root
from tkinter import *

def add_folder(name_folder):    
    print(name_folder)
    # add folder in file
    # with open("config.txt", "a+") as f:
    #     f.write(name_folder)
    with open("config.txt", "r+") as f:
        d = f.readlines()
        if name_folder not in d:
            print("OK")
            f.write(name_folder)
        else:
            print("already in")    

def remove_folder(name_folder):
    with open("config.txt", "r+") as f:
        d = f.readlines()
        f.seek(0)
        for i in d:
            if i != name_folder:
                f.write(i)
        f.truncate()

def read_folder_list():
    with open("config.txt", "r") as f:
        d = f.readlines()

        lists_folder = []

        for i in d:
            lists_folder.append(i)
    
    return lists_folder

            

# if __name__ == '__main__':
    
    pass