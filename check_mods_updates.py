import requests
from bs4 import BeautifulSoup
from icecream import ic
import tkinter
from tkinter import ttk
from tkinter import messagebox
from tkinter import simpledialog
import webbrowser
import threading

# pyinstaller --onefile --windowed --name="Check your mods updates" check_mods_updates.py

def start_check_update():
    """Start check_update in paralell so that it wont stop the whole program while searching for the new mods versions
    """
    global check_mods
    # We change the button to a progress_bar while searching
    check_mods = ttk.Progressbar(frame, orient="horizontal", length=100, mode="determinate", takefocus=True, maximum=100, value=0, style="")
    check_mods.grid(row=2, column=0, sticky="news", padx=20, pady=10)
    # And then we're starting the thread
    thread_check_update = threading.Thread(target=check_update, args=(global_mods,))
    thread_check_update.start()

def check_update(mods : list, new_mod : bool = False):
    """Check for an update for all the mods passed in argument

    Args:
        mods (list): list of mods to check
        new_mod (bool, optional): if it's adding a new mod instead of checking for every mod it's True. Defaults to False.
    """
    # We're loading the saves
    with open("./saved_updates.txt", "r", encoding="utf-8") as file:
        previous_update = eval(file.readline())
        # Go through every link to check if there is a new version available
        for mod in mods:
            thread_mod_update = threading.Thread(target=check_mod_update, args=(mod, new_mod, previous_update, mods,))
            thread_mod_update.start()

def check_mod_update(mod : str, new_mod : bool, previous_update : dict, mods : list):
    """Individually check for a new mod version

    Args:
        mod (str): link of the mod
        new_mod (bool): if it's adding a new mod instead of checking for every mod it's True
        previous_update (dict): dict of all the present mods versions
        mods (list): list of all the mods
    """
    global all_updates
    global new_versions
    global wrong_links
    global updated
    global check_mods

    # Thunderstore Mods
    if mod.split("=", 1)[0] == "Thunderstore Mod":
        for _ in range(1):
            try:
                soup = BeautifulSoup(requests.get(mod.split("=", 1)[1] + "/versions/" if mod.split("=", 1)[1][-1] != "/" else mod.split("=", 1)[1] + "versions/").text, "html.parser")
            except:
                wrong_links.append(mod.split("=", 1)[1])
                break
            for table in soup.find_all("table", class_="table mb-0"):
                last_update = table.text.strip().split("\n\n\n")[1].split("\n")
                last_update = str(last_update[0] + " " + last_update[1])
                all_updates[mod] = last_update
                # If the mod is already in the list it will search for an update
                try:
                    if previous_update[mod] != last_update:
                        updated = True
                        new_versions.append(mod.split("=", 1)[1])
                # And if not it will raise a KeyError
                except KeyError:
                    pass
    
    # Minecraft Mods
    elif mod.split("=", 1)[0][:14] == "Curseforge Mod":
        mod_found = False
        page = 1
        previous_response = ""
        mod_infos = mod.split("=", 1)[0].split("*")
        # We first need to check if we can find the mod simply with it's name
        while not mod_found:
            try:
                response = requests.get(f'https://api.curseforge.com/v1/mods/search?page={page}&pageSize=50', params={'gameId': str(all_games[mod_infos[1]]), 'categoryIds' : str(all_categories[mod_infos[1]][mod_infos[2]]), 'sortField' : '1', 'sortOrder' : 'desc', 'searchFilter' : mod.split("=", 1)[1]}, headers = headers)
            except:
                wrong_links.append(mod_infos[3])
                break
            # If we have some result we can check them
            if response.json()["data"] and response.json()["data"] != previous_response:
                for possible_mod in response.json()["data"]:
                    if possible_mod["name"] != mod.split("=", 1)[1]:
                        continue
                    else:
                        last_update = possible_mod["latestFilesIndexes"][0]["gameVersion"] + " " + possible_mod["latestFilesIndexes"][0]["filename"]
                        mod_found = True
                        # If the mod is already in the list it will search for an update
                        try:
                            if previous_update[mod] != last_update:
                                updated = True
                                new_versions.append(possible_mod["links"]["websiteUrl"])
                        # And if not it will raise a KeyError
                        except KeyError:
                            mod = f"{mod.split("=", 1)[0]}*{possible_mod["links"]["websiteUrl"]}={mod.split("=", 1)[1]}"
                        all_updates[mod] = last_update
                        break
                page += 50
            # Elif nothing pop's up we will try to access the mod with the mod author
            elif (not response.json()["data"] or response.json()["data"] == previous_response) and not mod_found:
                page = 1
                mod_author = simpledialog.askstring("Mod not found", "We can't find your mod, please can you enter below the EXACT name\nof the author of the mod you're searching for (paying attention to case):")
                if mod_author:
                    authorId = ""
                    # Firstly we need the name of the author to find his ID
                    while not authorId:
                        try:
                            response = requests.get(f'https://api.curseforge.com/v1/mods/search?page={page}&pageSize=50', params={'gameId': str(all_games[mod_infos[1]]), 'categoryIds' : str(all_categories[mod_infos[1]][mod_infos[2]]), 'sortField' : '1', 'sortOrder' : 'desc', 'searchFilter' : mod_author}, headers = headers)
                        except:
                            wrong_links.append(mod_infos[3])
                            break
                        if response.json()["data"] and response.json()["data"] != previous_response:
                            ic(response.json()["data"][0])
                            for author in response.json()["data"][0]["authors"]:
                                ic(author)
                                if author["name"] == mod_author:
                                    authorId = author["id"]
                                else:
                                    continue
                            page += 50
                        previous_response = response.json()["data"]
                    # And then we can search for the mod among all of this author mods
                    if authorId:
                        page = 1
                        while not mod_found:
                            response = requests.get(f'https://api.curseforge.com/v1/mods/search?page={page}&pageSize=50', params={'gameId': str(all_games[mod_infos[1]]), 'categoryIds' : str(all_categories[mod_infos[1]][mod_infos[2]]), 'sortField' : '1', 'sortOrder' : 'desc', 'authorId' : authorId}, headers = headers)
                            if response.json()["data"] and response.json()["data"] != previous_response:
                                for possible_mod in response.json()["data"]:
                                    if possible_mod["name"] != mod.split("=", 1)[1]:
                                        continue
                                    else:
                                        last_update = possible_mod["latestFilesIndexes"][0]["gameVersion"] + " " + possible_mod["latestFilesIndexes"][0]["filename"]
                                        mod_found = True
                                        # If the mod is already in the list it will search for an update
                                        try:
                                            if previous_update[mod] != last_update:
                                                updated = True
                                                new_versions.append(possible_mod["links"]["websiteUrl"])
                                        # And if not it will raise a KeyError
                                        except KeyError:
                                            mod = f"{mod.split("=", 1)[0]}*{possible_mod["links"]["websiteUrl"]}={mod.split("=", 1)[1]}"
                                        all_updates[mod] = last_update
                                        break
                                page += 50
            # All the error cases        
                            else:
                                wrong_links.append(mod.split("=", 1)[1])
                                mod_found = True
                            previous_response = response.json()["data"]
                    else:
                        wrong_links.append(mod.split("=", 1)[1])
                        break
                else:
                    wrong_links.append(mod.split("=", 1)[1])
                    break
            else:
                wrong_links.append(mod.split("=", 1)[1])
                break
            previous_response = response.json()["data"]

    # Or we're adding the mod the wrong_links list to tell the user which links are not accessible
    else:
        wrong_links.append(mod.split("=", 1)[1])
    
    # If it's not a new mod we're updating the progress bar percentage
    if not new_mod:
        check_mods['value'] = len(all_updates) * 100 / len(previous_update)

    # If it's the last mod, we're telling the user the news
    if len(all_updates) == len(mods):
        info_check_update(new_mod, previous_update, mods)

def info_check_update(new_mod : bool, previous_update : dict, mods : list):
    """Print what needs to be print compared to what have been found while checking the mods versions

    Args:
        new_mod (bool): if it's adding a new mod instead of checking for every mod it's True
        previous_update (dict): dict of all the present mods versions
        mods (list): list of all the mods
    """
    global all_updates
    global new_versions
    global wrong_links
    global updated
    global global_mods
    # Tell everything is up to date
    if not updated:
        if not new_mod:
            # Save the last mods versions
            with open("./saved_updates.txt", "w", encoding="utf-8") as file:
                file.write(str(dict(sorted(all_updates.items(), key=lambda x: x[0].split("/")[7] if x[0].split("=")[0] == "Thunderstore Mod" else x[0].split("=")[1]))))
            tkinter.messagebox.showinfo(title="No update", message="Everything is up to date !")
            # Tell the user which mods are not accessible
            if len(wrong_links) > 0:
                tkinter.messagebox.showwarning(title="Link error", message=f"The following links are not supported or not accessible and have been deleted from the list :\n{'\n'.join(mod.split("=", 1)[1] for mod in wrong_links)}")
        else:
            # Adding the last version of the new mod to the save file
            with open("./saved_updates.txt", "w", encoding="utf-8") as file:
                update_dict = {**previous_update, **all_updates}
                file.write(str(dict(sorted(update_dict.items(), key=lambda x: x[0].split("/")[7] if x[0].split("=")[0] == "Thunderstore Mod" else x[0].split("=")[1]))))
            # Tell the user which mods are not accessible
            if len(wrong_links) > 0:
                tkinter.messagebox.showwarning(title="Link error", message=f"The mod {mods[0].split("=", 1)[1]} that you're trying to add is not supported or not accessible and has not been added to the list")
            # If the mod have not been added, tell the user that there was an error with the link given
            elif all_updates == {}:
                tkinter.messagebox.showwarning(title="Link error", message=f"The mod {mods[0].split("=", 1)[1]} that you're trying to add is not a valid link and has not been added to the list")
            # We are loading all the mods including the new one if it's successful
            else:
                with open("./saved_updates.txt", "r") as file:
                    file_mods = eval(file.readline())
                    global_mods = [mod for mod in file_mods.keys()]
                mods_listing_text.config(state=tkinter.NORMAL)
                mods_listing_text.delete("1.0", tkinter.END)
                mods_listing_text.insert("1.0", mods_listing())
                mods_listing_text.config(state=tkinter.DISABLED)
                new_mod_entry.delete(0, tkinter.END)
                mods_listing_text["height"] = len(global_mods) if len(global_mods) <= 20 else 20
                add_mod_button["state"] = "normal"
                tkinter.messagebox.showinfo(title="Mod added", message=f"The mod {mods[0].split("=", 1)[1]} has been added to the list successfully !")
    # Or tell to update in a new window
    else:
        with open("./saved_updates.txt", "w", encoding="utf-8") as file:
            file.write(str(dict(sorted(all_updates.items(), key=lambda x: x[0].split("/")[7] if x[0].split("=")[0] == "Thunderstore Mod" else x[0].split("=")[1]))))
        updates_window = tkinter.Toplevel()
        updates_window.title("Updates found")
        # Updated mods
        updates_text_label = tkinter.Label(updates_window, text="The following mods have a new version available :",justify="left")
        updates_text_label.pack(padx=10, pady=5)
        updates_text_widget = tkinter.Text(updates_window, wrap="word", height=10, width=100)
        updates_text_widget.insert("1.0", '\n'.join(mod for mod in new_versions))
        updates_text_widget.config(state=tkinter.DISABLED)
        updates_text_widget.pack(padx=10, pady=5)
        # Open in browser
        updates = new_versions
        open_browser_button = tkinter.Button(updates_window, text="Open links in browser", command=lambda: open_browser(updates))
        open_browser_button.pack(padx=10, pady=5)
        # Close window button
        close_button = tkinter.Button(updates_window, text="Close", command=updates_window.destroy)
        close_button.pack(padx=10, pady=5)
        # Tell the user which mods are not accessible
        if len(wrong_links) > 0:
            tkinter.messagebox.showwarning(title="Link error", message=f"The following links are not supported or not accessible anymore and have been deleted from the list :\n{'\n'.join(mod for mod in wrong_links)}")
    # Reinitialization of all the variables
    all_updates = {}
    new_versions = []
    wrong_links = []
    updated = False
    # We reinitialize the check_update button
    check_mods = tkinter.Button(frame, text="Check all mods versions", command=start_check_update)
    check_mods.grid(row=2, column=0, sticky="news", padx=20, pady=10)

def open_browser(updates : list):
    """Open all the given links in the browser

    Args:
        updates (list): list of links to open
    """
    for mod in updates:
        webbrowser.open(mod)

def mods_listing():
    """Create a string of all the links of the all the mods to show to the user

    Returns:
        str: all the links to show
    """
    global global_mods
    mods_list = ""
    for mod in global_mods:
        if mod != global_mods[-1]:
            if mod.split("=", 1)[0] == "Thunderstore Mod":
                mods_list += f"{mod.split("=", 1)[1].split("/")[4]} Mod : {mod.split("=", 1)[1].split("/")[7]} | {mod.split("=", 1)[1]}\n"
            else:
                mods_list += f"{mod.split("=", 1)[0].split("*")[1]} {mod.split("=", 1)[0].split("*")[2]} : {mod.split("=", 1)[1]} | {mod.split("=", 1)[0].split("*")[3]}\n"
        else:
            if mod.split("=", 1)[0] == "Thunderstore Mod":
                mods_list += f"{mod.split("=", 1)[1].split("/")[4]} Mod : {mod.split("=", 1)[1].split("/")[7]} | {mod.split("=", 1)[1]}"
            else:
                mods_list += f"{mod.split("=", 1)[0].split("*")[1]} {mod.split("=", 1)[0].split("*")[2]} : {mod.split("=", 1)[1]} | {mod.split("=", 1)[0].split("*")[3]}"
    longest_line = 0
    for line in mods_list.split("\n"):
        longest_line = len(line.split("|")[0]) if len(line.split("|")[0]) > longest_line else longest_line
    new_mod_list = ""
    for line in mods_list.split("\n"):
        if mods_list.split("\n")[-1] == line:
            new_mod_list = f"{new_mod_list}{line.split("|")[0]}{(longest_line-len(line.split("|")[0]))*" "}|{line.split("|")[1]}"
        else:
            new_mod_list = f"{new_mod_list}{line.split("|")[0]}{(longest_line-len(line.split("|")[0]))*" "}|{line.split("|")[1]}\n"
    return new_mod_list

def change_mod_type(event):
    """Allow the user to choose to add a Thunderstore mod or a Curseforge mod
    """
    global new_mod_label
    global new_mod_type_combobox
    global new_mod_entry
    global new_mod_game_combobox
    global new_mod_category_combobox
    # If the user selected "Thunderstore Mod" we're changing the mod input zone to adapt the UI to this choice
    if new_mod_type_combobox.get() == "Thunderstore Mod":
        new_mod_label["text"] = "Put the link to the Thunderstore mod page here !\nFormat : 'https://thunderstore.io/c/lethal-company/p/BepInEx/BepInExPack'"
        new_mod_type_combobox["values"] = ["Curseforge Mod"]
        new_mod_game_combobox.destroy()
        new_mod_category_combobox.destroy()
        new_mod_game_combobox = ttk.Combobox(add_mods_frame, values=[game for game in sorted(all_games.keys())], state="readonly", justify="left")
        new_mod_category_combobox = ttk.Combobox(add_mods_frame, values=[], state="readonly", justify="left")
        new_mod_label.grid(column=1)
        new_mod_entry.grid(column=1)
    # Elif the user selected "Curseforge Mod" we're changing the mod input zone to adapt the UI to his choice
    elif new_mod_type_combobox.get() == "Curseforge Mod":
        new_mod_label["text"] = "Put the EXACT name of your Minecraft mod here !\nIt's better to simply copy/paste it from the mod website"
        new_mod_type_combobox["values"] = ["Thunderstore Mod"]
        new_mod_game_combobox = ttk.Combobox(add_mods_frame, values=[game for game in sorted(all_games.keys())], state="readonly", justify="left")
        new_mod_game_combobox.set("Minecraft")
        new_mod_game_combobox.bind("<<ComboboxSelected>>", get_categories)
        new_mod_game_combobox.grid(row=0, column=1)
        new_mod_category_combobox = ttk.Combobox(add_mods_frame, values=[], state="readonly", justify="left")
        get_categories(None)
        new_mod_category_combobox.grid(row=1, column=1)
        new_mod_label.grid(column=2)
        new_mod_entry.grid(column=2)

def add_mod(event):
    """Add a given mod to the list
    """
    global global_mods
    if new_mod_type_combobox.get() == "Curseforge Mod":
        mod_to_add = f"{new_mod_type_combobox.get()}*{new_mod_game_combobox.get()}*{new_mod_category_combobox.get()}={new_mod_entry.get()}"
        # If we already have the mod it will ask to the user if he wants to delete this mod
        for existing_mod in global_mods:
            if existing_mod.split("=")[0].split("*")[0] == "Curseforge Mod" and mod_to_add == f"{existing_mod.split("=")[0].split("*")[0]}*{existing_mod.split("=")[0].split("*")[1]}*{existing_mod.split("=")[0].split("*")[2]}={existing_mod.split("=")[1]}":
                response = tkinter.messagebox.askquestion(title="Delete", message="This mod is already in your list, would you like to delete it ?")
                # If yes we are deleting the mod from the list
                if response == "yes":
                    with open('./saved_updates.txt', "r") as file:
                        file_dict = eval(file.readline())
                        global_mods = [mod for mod in file_dict.keys() if mod != existing_mod]
                    with open('./saved_updates.txt', "w") as file:
                        del file_dict[existing_mod]
                        file.write(str(dict(sorted(file_dict.items(), key=lambda x: x[0].split("/")[7] if x[0].split("=")[0] == "Thunderstore Mod" else x[0].split("=")[1]))))
                    mods_listing_text.config(state=tkinter.NORMAL)
                    mods_listing_text.delete("1.0", tkinter.END)
                    mods_listing_text.insert("1.0", mods_listing())
                    mods_listing_text.config(state=tkinter.DISABLED)
                    new_mod_entry.delete(0, tkinter.END)
                    mods_listing_text["height"] = len(global_mods) if len(global_mods) <= 20 else 20
                    tkinter.messagebox.showinfo(title="Deleted", message=f"The mod {existing_mod.split("=", 1)[1]} has been deleted with success !")
                break
            else:
                continue
        # And if it's not already in the list we're adding it !
        else:
            add_mod_button["state"] = "disabled"
            check_update([mod_to_add], True)
    else:
        if new_mod_entry.get()[-1] == "/":
            mod_to_add = f"{new_mod_type_combobox.get()}={new_mod_entry.get()[:-1]}"
        else:
            mod_to_add = f"{new_mod_type_combobox.get()}={new_mod_entry.get()}"
        # If we already have the mod it will ask to the user if he wants to delete this mod
        if mod_to_add in global_mods:
            response = tkinter.messagebox.askquestion(title="Delete", message="This mod is already in your list, would you like to delete it ?")
            # If yes we are deleting the mod from the list
            if response == "yes":
                with open('./saved_updates.txt', "r") as file:
                    file_dict = eval(file.readline())
                    global_mods = [mod for mod in file_dict.keys() if mod != mod_to_add]
                with open('./saved_updates.txt', "w") as file:
                    del file_dict[mod_to_add]
                    file.write(str(dict(sorted(file_dict.items(), key=lambda x: x[0].split("/")[7] if x[0].split("=")[0] == "Thunderstore Mod" else x[0].split("=")[1]))))
                mods_listing_text.config(state=tkinter.NORMAL)
                mods_listing_text.delete("1.0", tkinter.END)
                mods_listing_text.insert("1.0", mods_listing())
                mods_listing_text.config(state=tkinter.DISABLED)
                new_mod_entry.delete(0, tkinter.END)
                mods_listing_text["height"] = len(global_mods) if len(global_mods) <= 20 else 20
                tkinter.messagebox.showinfo(title="Deleted", message=f"The mod {mod_to_add.split("=", 1)[1]} has been deleted with success !")
        # And if it's not already in the list we're adding it !
        else:
            add_mod_button["state"] = "disabled"
            check_update([mod_to_add], True)

def get_categories(event):
    """We're sending the good categories to the category box
    """
    new_mod_category_combobox["values"] = sorted([categorie for categorie in all_categories[new_mod_game_combobox.get()].keys()])
    new_mod_category_combobox.set(new_mod_category_combobox["values"][0])

def get_games():
    """We're getting all the available games and their categories
    """
    response_game = requests.get('https://api.curseforge.com/v1/games', headers = headers)
    loaded = len(response_game.json()["data"])
    for games in response_game.json()["data"]:
        all_games[games["name"]] = games["id"]
        loaded -= 1
        get_games_categories_thread = threading.Thread(target=get_games_categories, args=(games, loaded,))
        get_games_categories_thread.start()

def get_games_categories(game : dict, loaded : int):
    """We're getting all the categories of a given game

    Args:
        game (dict): the given game
        loaded (int): to know if everything has been loaded (when it's equal to 0)
    """
    response_cat = requests.get('https://api.curseforge.com/v1/categories', params={'gameId': str(game["id"])}, headers = headers)
    all_game_categories = {}
    for categories in response_cat.json()["data"]:
        all_game_categories[categories["name"]] = categories["id"]
    all_categories[game["name"]] = all_game_categories
    if loaded == 0:
        check_mods["state"] = "normal"
        new_mod_type_combobox["state"] = "readonly"


if __name__ == "__main__":
    headers = {'Accept': 'application/json', 'x-api-key': 'YOUR CURSEFORGE API KEY'}
    all_updates = {}
    new_versions = []
    wrong_links = []
    updated = False
    all_games = {}
    all_categories = {}
    games_thread = threading.Thread(target=get_games)
    games_thread.start()

    try:
        # Loading of all the mods
        with open("./saved_updates.txt", "r") as file:
            file_mods = eval(file.readline())
            global_mods = sorted([mod for mod in file_mods.keys()], key=lambda x: x.split("/")[-1] if x.split("=")[0] == "Thunderstore Mod" else x.split("=")[1])
    except:
        # If the file does not exist we're creating it
        with open("./saved_updates.txt", "w") as file:
            file.write("{}")
        global_mods = []

    # Creation of the interface
    window = tkinter.Tk()
    window.title("Check your mods updates")

    frame = tkinter.Frame(window)
    frame.pack()

    # Mods listing zone
    details_frame =tkinter.LabelFrame(frame, text="Mods to check")
    details_frame.grid(row= 0, column=0, padx=20, pady=10)
 
    # Mods listing
    mods_listing_text = tkinter.Text(details_frame, wrap="word", height=len(global_mods) if len(global_mods) <= 20 else 20, width=150)
    mods_listing_text.insert("1.0", mods_listing())
    mods_listing_text.config(state=tkinter.DISABLED)
    mods_listing_text.pack(padx=10, pady=5)

    for widget in details_frame.winfo_children():
        widget.grid_configure(padx=10, pady=5)

    # Add mods zone
    add_mods_frame =tkinter.LabelFrame(frame, text="Add a new mod")
    add_mods_frame.grid(row= 1, column=0, padx=20, pady=10)

    # Mod Category
    new_mod_type_label = tkinter.Label(add_mods_frame, text="Mod type")
    new_mod_type_label.grid(row=0, column=0)
    new_mod_type_combobox = ttk.Combobox(add_mods_frame, values=["Curseforge Mod"], state="disabled", justify="left")
    new_mod_type_combobox.set("Thunderstore Mod")
    new_mod_type_combobox.grid(row=1, column=0)
    new_mod_type_combobox.bind("<<ComboboxSelected>>", change_mod_type) 

    # Placeholders for the special game and category selection for curseforge mods
    new_mod_game_combobox = ttk.Combobox()
    new_mod_category_combobox = ttk.Combobox()

    # Add mod
    new_mod_label = tkinter.Label(add_mods_frame, text="Put the link to the Thunderstore mod page here !\nFormat : 'https://thunderstore.io/c/lethal-company/p/BepInEx/BepInExPack'")
    new_mod_label.grid(row=0, column=1)
    new_mod_entry = tkinter.Entry(add_mods_frame, width=100)
    new_mod_entry.grid(row=1, column=1)

    # Add mod button
    add_mod_button = tkinter.Button(add_mods_frame, text="Add or delete the mod", command= lambda: add_mod(None))
    add_mod_button.grid(row=2, column=0, columnspan=3, sticky="news", padx=20, pady=10)

    for widget in add_mods_frame.winfo_children():
        widget.grid_configure(padx=10, pady=5)

    # Check mods version
    check_mods = tkinter.Button(frame, text="Check all mods versions", command=start_check_update, state="disabled")
    check_mods.grid(row=2, column=0, sticky="news", padx=20, pady=10)
    
    window.mainloop()