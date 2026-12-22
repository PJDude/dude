#!/usr/bin/python3

####################################################################################
#
#  Copyright (c) 2022-2026 Piotr Jochymek
#
#  MIT License
#
#  Permission is hereby granted, free of charge, to any person obtaining a copy
#  of this software and associated documentation files (the "Software"), to deal
#  in the Software without restriction, including without limitation the rights
#  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#  copies of the Software, and to permit persons to whom the Software is
#  furnished to do so, subject to the following conditions:
#
#  The above copyright notice and this permission notice shall be included in all
#  copies or substantial portions of the Software.
#
#  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#  SOFTWARE.
#
####################################################################################

from pathlib import Path
from re import search

from signal import signal,SIGINT

from tkinter import Tk,Toplevel,PhotoImage,Menu,PanedWindow,Label,LabelFrame,Frame,StringVar,BooleanVar,IntVar,TclVersion,TkVersion,Menubutton as TkMenubutton
from tkinter.ttk import Checkbutton,Radiobutton,Treeview,Scrollbar,Button,Entry,Combobox,Scale,Style,Menubutton,Separator,Notebook
from tkinter.filedialog import askdirectory,asksaveasfilename

if TkVersion<9.0:
    print('drop active !')
    from tkinterdnd2 import DND_FILES, TkinterDnD
else:
    print('no drop !')

from collections import defaultdict
from traceback import format_stack

from fnmatch import fnmatch

from time import sleep,strftime,time,perf_counter,perf_counter_ns

import sys
from sys import exit as sys_exit
import logging
from shutil import which as shutil_which

from platform import node

from os import sep,stat,scandir,readlink,rmdir,system,getcwd,name as os_name,environ as os_environ
from gc import disable as gc_disable, enable as gc_enable,collect as gc_collect,set_threshold as gc_set_threshold, get_threshold as gc_get_threshold

from os.path import abspath,normpath,dirname,join as path_join,isfile as path_isfile,split as path_split,exists as path_exists,isdir, splitext as path_splitext

from collections import deque
from psutil import disk_partitions

from subprocess import Popen

#lazyfied
#from configparser import ConfigParser
#from shutil import rmtree
#from PIL import Image, ImageTk
#from PIL.ImageTk import PhotoImage as ImageTk_PhotoImage
#from PIL.Image import BILINEAR,open as image_open

windows = bool(os_name=='nt')

if windows:
    from os import startfile
    from win32api import GetVolumeInformation

from send2trash import send2trash

from core import *
import console
import dialogs
from dialogs import *
from text import LANGUAGES

from dude_images import dude_image

import gui_dialogs
import gui_navigation
import gui_duplicates
import windows_context_menu

from pypdf import PdfReader

l_info = logging.info
l_warning = logging.warning
l_error = logging.error

langs=LANGUAGES()
STR=langs.STR

###########################################################################################################################################

CFG_THEME='theme'
CFG_KEY_include_hidden = 'include_hidden'
CFG_KEY_LOG_SKIPPED='log_skipped'
CFG_KEY_SHOW_FULL_FILE_HASH='show_full_file_hash'
CFG_KEY_SHOW_TOOLTIPS_INFO='show_tooltips_info'
CFG_KEY_SHOW_TOOLTIPS_HELP='show_tooltips_help'
CFG_KEY_SHOW_SIZE_COLUMN='show_size_column'
CFG_KEY_SHOW_COPIES_COLUMN='show_copies_column'
CFG_KEY_SHOW_CHANGE_TIME_COLUMN='show_change_time_column'
CFG_KEY_PREVIEW_AUTO_UPDATE='preview_auto_update'
CFG_KEY_AUTO_MARK='auto_mark'
CFG_KEY_FORGET_DIALOG='forget_dialog'
CFG_KEY_FULL_PATHS='show_full_paths'
CFG_KEY_SHOW_MODE='show_mode'
CFG_KEY_REL_SYMLINKS='relative_symlinks'

CFG_KEY_EXCLUDE_REGEXP='excluderegexpp'

CFG_ERASE_EMPTY_DIRS='erase_empty_dirs'
CFG_ABORT_ON_ERROR='abort_on_error'
CFG_SEND_TO_TRASH='send_to_trash'
CFG_CONFIRM_SHOW_FILE_HASH_SIZE='confirm_show_file_hash_size'
CFG_CONFIRM_SHOW_LINKSTARGETS='confirm_show_links_targets'

CFG_ALLOW_DELETE_ALL='allow_delete_all'
CFG_SKIP_INCORRECT_GROUPS='skip_incorrect_groups'
CFG_ALLOW_DELETE_NON_DUPLICATES='allow_delete_non_duplicates'

CFG_KEY_EXCLUDE='exclude'
CFG_KEY_WRAPPER_FILE = 'file_open_wrapper'
CFG_KEY_WRAPPER_FOLDERS = 'folders_open_wrapper'
CFG_KEY_WRAPPER_FOLDERS_PARAMS = 'folders_open_wrapper_params'

CFG_KEY_SEARCH_TXT_STRING = 'search_txt_string'
CFG_KEY_SEARCH_TXT_CS = 'search_txt_cs'

CFG_KEY_FIND_STRING_0 = 'find_string_0'
CFG_KEY_FIND_STRING_1 = 'find_string_1'

CFG_KEY_FIND_RE_0 = 'find_re_0'
CFG_KEY_FIND_RE_1 = 'find_re_1'

CFG_KEY_MARK_STRING_0 = 'mark_string_0'
CFG_KEY_MARK_STRING_1 = 'mark_string_1'

CFG_KEY_MARK_RE_0 = 'mark_re_0'
CFG_KEY_MARK_RE_1 = 'mark_re_1'

CFG_KEY_SHOW_PREVIEW = 'preview_shown'

CFG_LANG = 'lang'
CFG_RECENTS = 'recents'

cfg_defaults={
    CFG_THEME:'Vista' if windows else 'Clam',
    CFG_KEY_include_hidden:False,
    CFG_KEY_LOG_SKIPPED:False,
    CFG_KEY_SHOW_FULL_FILE_HASH:False,
    CFG_KEY_SHOW_TOOLTIPS_INFO:True,
    CFG_KEY_SHOW_TOOLTIPS_HELP:True,
    CFG_KEY_SHOW_SIZE_COLUMN:True,
    CFG_KEY_SHOW_COPIES_COLUMN:True,
    CFG_KEY_SHOW_CHANGE_TIME_COLUMN:True,
    CFG_KEY_PREVIEW_AUTO_UPDATE:True,
    CFG_KEY_AUTO_MARK:True,
    CFG_KEY_FORGET_DIALOG:True,
    CFG_KEY_FULL_PATHS:False,
    CFG_KEY_SHOW_MODE:'0',
    CFG_KEY_REL_SYMLINKS:True,
    CFG_KEY_EXCLUDE_REGEXP:False,
    CFG_ERASE_EMPTY_DIRS:True,
    CFG_ABORT_ON_ERROR:True,
    CFG_SEND_TO_TRASH:True,
    CFG_CONFIRM_SHOW_FILE_HASH_SIZE:False,
    CFG_CONFIRM_SHOW_LINKSTARGETS:True,
    CFG_ALLOW_DELETE_ALL:False,
    CFG_SKIP_INCORRECT_GROUPS:True,
    CFG_ALLOW_DELETE_NON_DUPLICATES:False,
    CFG_KEY_WRAPPER_FILE:'',
    CFG_KEY_WRAPPER_FOLDERS:'',
    CFG_KEY_WRAPPER_FOLDERS_PARAMS:'2',
    CFG_KEY_EXCLUDE:'',
    CFG_KEY_SEARCH_TXT_STRING:'',
    CFG_KEY_SEARCH_TXT_CS:False,
    CFG_KEY_FIND_STRING_0:'*',
    CFG_KEY_FIND_STRING_1:'*',
    CFG_KEY_FIND_RE_0:False,
    CFG_KEY_FIND_RE_1:False,
    CFG_KEY_MARK_STRING_0:'*',
    CFG_KEY_MARK_STRING_1:'*',
    CFG_KEY_MARK_RE_0:False,
    CFG_KEY_MARK_RE_1:False,
    CFG_KEY_SHOW_PREVIEW:True,
    CFG_LANG:'English',
    CFG_RECENTS:''
}

NAME={DELETE:'Delete',SOFTLINK:'Softlink',HARDLINK:'Hardlink',WIN_LNK:'.lnk file'}

HOMEPAGE='https://github.com/PJDude/dude'

TEXT_EXTENSIONS = ('.txt','.bat','.sh','.md','.html','.py','.cpp','.h','.ini','.tcl','.xml','.url','.lnk','.diz','.lng','.log','.rc','.csv','.ps1','.js','.v','.sv','.do')

#DE_NANO = 1_000_000_000

def get_dev_labes_dict():
    from subprocess import run as subprocess_run
    from json import loads as json_loads

    lsblk = subprocess_run(['lsblk','-fJ'],capture_output = True,text = True)
    lsblk.dict = json_loads(lsblk.stdout)

    res_map = {}
    def dict_parse(src_dict,res_map):
        if 'children' in src_dict:
            for l_elem in src_dict['children']:
                d_l_elem = dict(l_elem)
                dict_parse(d_l_elem,res_map)

        for mountpoint in src_dict['mountpoints']:
            res_map[mountpoint] = src_dict['label']

    for l_elem in lsblk.dict['blockdevices']:
        d_l_elem = dict(l_elem)
        dict_parse(d_l_elem,res_map)

    return res_map

class Config:
    def __init__(self,config_dir):
        from configparser import ConfigParser

        #l_debug('Initializing config: %s', config_dir)
        self.config = ConfigParser()
        self.config.add_section('main')
        self.config.add_section('geometry')
        #self.config.add_section('preview')

        self.path = config_dir
        self.file = self.path + '/cfg.ini'

    def write(self):
        l_info('writing config')
        Path(self.path).mkdir(parents=True,exist_ok=True)
        try:
            with open(self.file, 'w',encoding='utf-8') as configfile:
                self.config.write(configfile)
        except Exception as e:
            l_error(e)

    def read(self):
        l_info('reading config')
        if path_isfile(self.file):
            try:
                with open(self.file, 'r',encoding='utf-8') as configfile:
                    self.config.read_file(configfile)
            except Exception as e:
                l_error(e)
        else:
            l_warning('no config file: %s',self.file)

    def set(self,key,val,section='main'):
        self.config.set(section,key,str(val))

    def set_bool(self,key,val,section='main'):
        self.config.set(section,key,('0','1')[val])

    def get(self,key,default='',section='main'):
        try:
            res=self.config.get(section,key)
        except Exception as e:
            l_warning('gettting config key: %s',key)
            l_warning(e)
            res=default
            if not res or res=='':
                res=cfg_defaults[key]

            self.set(key,res,section=section)

        return str(res)

    def get_bool(self,key,section='main'):
        try:
            res=self.config.get(section,key)
            return res=='1'

        except Exception as e:
            l_warning('gettting config key: %s',key)
            l_warning(e)
            res=cfg_defaults[key]
            self.set_bool(key,res,section=section)
            return res

###########################################################
def measure(func):
    def wrapper(*args,**kwargs):
        t0=perf_counter()
        res = func(*args,**kwargs)
        t1=perf_counter()

        print(f'timed {func.__name__}:',t1-t0)
        return res

    return wrapper

###########################################################
class Image_Cache:
    def __init__(self):
        from threading import Thread
        from PIL.Image import BILINEAR, open as image_open
        from PIL.ImageTk import PhotoImage as ImageTk_PhotoImage
        from math import floor

        self.BILINEAR = BILINEAR
        self.image_open = image_open
        self.ImageTk_PhotoImage=ImageTk_PhotoImage

        self.init_all()

        self.max_threads = cpu_count()
        self.max_cache=4*self.max_threads

        self.pre_and_next_range=max(floor(self.max_threads/2),1)

        if env_dude_preload:=os_environ.get('DUDE_PRELOAD'):
            print(f'{env_dude_preload=}')
            try:
                env_dude_preload_int = int(env_dude_preload)
            except Exception as e:
                print('DUDE_PRELOAD Error:',e)
                sys_exit(5)
            else:
                if env_dude_preload_int>0:
                    self.pre_and_next_range=env_dude_preload_int
                else:
                    print('DUDE_PRELOAD !<0:',e)
                    sys_exit(6)

        self.window_size = (100,100)
        self.txt_label_heigh = 0

        self.current_ratio = 1.0
        self.threads_keep_looping = True

        self.read_ahead_threads = {}
        self.read_ahead_pools = {}

        self.read_ahead_pools_insert_index=0

        for i in range(self.max_threads):
            self.read_ahead_pools[i]={}
            self.read_ahead_threads[i] = Thread(target=lambda i = i : self.read_ahead_threaded_loop(i),daemon=True)
            self.read_ahead_threads[i].start()

    def read_ahead_pools_insert(self,path):
        self.read_ahead_pools[self.read_ahead_pools_insert_index][perf_counter_ns()] = path

        self.read_ahead_pools_insert_index += 1
        self.read_ahead_pools_insert_index %= self.max_threads

    def init_all(self):
        #print('init all')
        self.cache_scaled_file={}

    def read_ahead_threaded_loop(self,thread_id):
        this_thread_pool = self.read_ahead_pools[thread_id]
        this_thread_pool_keys=this_thread_pool.keys

        self_BILINEAR = self.BILINEAR
        self_image_open = self.image_open
        self_cache_scaled_file = self.cache_scaled_file

        while self.threads_keep_looping:
            timestamp_keys=this_thread_pool_keys()

            if not timestamp_keys:
                sleep(0.1)
                continue

            first_timestamp_key=min(timestamp_keys)
            path = this_thread_pool[first_timestamp_key]
            del this_thread_pool[first_timestamp_key]

            if not path_isfile(path):
                sleep(0.1)
                continue

            window_width,window_height = self.window_size

            try:
                timestamp_key_done,scaled_image_done,width_done,height_done,ratio_done,window_width_done,window_height_done = self_cache_scaled_file[path]

                if (window_width==window_width_done and window_height==window_height_done) or scaled_image_done is None:
                    continue
            except:
                #pass

                try:
                    full_image = self_image_open(path)
                    if full_image.mode != 'RGBA':
                        full_image = full_image.convert("RGBA")

                    height = full_image.height
                    ratio_y = height/(window_height-self.txt_label_heigh)

                    width = full_image.width
                    ratio_x = width/window_width

                    ratio = max(ratio_x,ratio_y,1)

                    scaled_image = full_image if ratio==1 else full_image.resize( ( int (width/ratio), int(height/ratio)) ,self_BILINEAR)

                    self_cache_scaled_file[path] = first_timestamp_key,scaled_image,width,height,ratio,window_width,window_height

                except Exception as e:
                    print('get_cached_full_image Error:',e)
                    self_cache_scaled_file[path] = first_timestamp_key,None,0,0,1,0,0

        sys_exit()

    def end(self):
        self.threads_keep_looping=False
        self.init_all()

        for thread in self.read_ahead_threads.values():
            thread.join()

    def set_window_size(self,window_size,txt_label_heigh):
        if self.window_size != window_size or self.txt_label_heigh != txt_label_heigh:
            self.window_size = window_size
            self.txt_label_heigh = txt_label_heigh

    def get_photo_image(self,path,tkwindow):
        self_cache_scaled_file = self.cache_scaled_file
        self_ImageTk_PhotoImage = self.ImageTk_PhotoImage
        while True:
            try:
                timestamp_key,scaled_image,width,height,ratio,window_width,window_height = self_cache_scaled_file[path]

                if scaled_image:
                    self.scaled_photoimage = self_ImageTk_PhotoImage(scaled_image)

                    #self ! - bo zniknie ?
                    self_cache_scaled_file[path] = perf_counter_ns(),scaled_image,width,height,ratio,window_width,window_height

                    if len(self_cache_scaled_file.items())>self.max_cache:
                        temp_time_dict = {update_time:path for path,(update_time,scaled_image_var,width_var,height_var,ratio_var,window_width_var,window_height_var) in self_cache_scaled_file.items()}
                        min_time = min(temp_time_dict.keys())
                        oldest_path=temp_time_dict[min_time]
                        del self_cache_scaled_file[oldest_path]

                    return self.scaled_photoimage,f'{width} x {height} pixels' + (f' ({round(100.0/ratio)}%)' if ratio>1 else '')

                self.scaled_photoimage,width,height,ratio = None,0,0,1
                break
            except:
                if any(self.read_ahead_pools):
                    tkwindow.after(10)
                    continue

                self.scaled_photoimage,width,height,ratio = None,0,0,1
                break

        return None,'get_photo_image error:1'

###########################################################

class Gui(gui_dialogs.GuiDialogsMixin, gui_navigation.GuiNavigationMixin, gui_duplicates.GuiDuplicatesMixin):
    MAX_PATHS=8

    sel_path_full=''

    block_processing_stack=['init']
    block_processing_stack_append = block_processing_stack.append
    block_processing_stack_pop = block_processing_stack.pop

    def processing_off(self,caller_id=None):
        self.block_processing_stack_append(caller_id)

        disable = lambda menu : self.menubar_entryconfig(menu, state="disabled")

        _ = {disable(menu) for menu in ('file','navigation','help') }

        self.menubar_config(cursor='watch')
        self.main_config(cursor='watch')
        self.toolbar_refresh()

    def processing_on(self):
        self.block_processing_stack_pop()

        if not self.block_processing_stack:
            if not self.menu_state_stack:
                norm = lambda menu : self.menubar_entryconfig(menu, state="normal")
                _ = {norm(menu) for menu in ('file','navigation','help') }

            self.main_config(cursor='')
            self.menubar_config(cursor='')
        self.toolbar_refresh()

    #######################################################################
    action_abort=False

    def progress_dialog_abort(self):
        self.status(STR("Abort pressed ..."))
        l_info("Abort pressed ...")
        self.action_abort=True

    def register_windows_context_menu(self):
        try:
            windows_context_menu.register(
                DUDE_EXECUTABLE_FILE,
                DUDE_FILE,
                is_frozen,
            )
        except OSError as error:
            l_error('Windows context menu registration failed: %s', error)
            self.get_info_dialog_on_main().show(STR('Error'), str(error))
            return

        self.get_info_dialog_on_main().show(
            STR('OK'),
            STR('The "Scan with DUDE" command is now available for folders in Windows Explorer.'),
        )

    def unregister_windows_context_menu(self):
        try:
            windows_context_menu.unregister()
        except OSError as error:
            l_error('Windows context menu removal failed: %s', error)
            self.get_info_dialog_on_main().show(STR('Error'), str(error))
            return

        self.get_info_dialog_on_main().show(
            STR('OK'),
            STR('The "Scan with DUDE" command was removed from Windows Explorer.'),
        )

    other_tree={}

    def handle_sigint(self):
        self.status(STR("Received SIGINT signal"))
        l_warning("Received SIGINT signal")
        self.action_abort=True

    def preview_yscrollcommand(self,v1,v2):
        if v1=='0.0' and v2=='1.0':
            self.preview_text_vbar.grid_forget()
        else:
            self.preview_text_vbar.set(v1,v2)
            self.preview_text_vbar.grid(row=0,column=1,sticky='ns')

    def preview_xscrollcommand(self,v1,v2):
        if v1=='0.0' and v2=='1.0':
            self.preview_text_hbar.grid_forget()
        else:
            self.preview_text_hbar.set(v1,v2)
            self.preview_text_hbar.grid(row=1,column=0,sticky='we')

    lang_dict=LANGUAGES.lang_dict

    def __init__(self,cwd,paths_to_add=None,exclude=None,exclude_regexp=None,norun=None,images_mode_tuple=None,size_min_str=0,size_max_str=0):
        # Mixins resolve shared helpers and settings from this module's globals.
        dialogs.bind_app_globals(globals())
        gui_dialogs.bind_app_globals(globals())
        gui_navigation.bind_app_globals(globals())
        gui_duplicates.bind_app_globals(globals())
        images,ihash,idivergence,rotations,imin,imax,igps = images_mode_tuple if images_mode_tuple else (False,0,0,False,0,0,False)

        gc_disable()

        self.cwd=cwd
        self.last_dir=self.cwd

        self.preview_shown=False
        self.preview_update_after_id=None

        self.cfg = Config(CONFIG_DIR)
        self.cfg.read()

        self.cfg_get_bool=self.cfg.get_bool
        self.cfg_get=self.cfg.get

        langs.set( self.cfg_get(CFG_LANG) )

        self.exclude_frames=[]
        self.exclude_entry_var={}
        self.exclude_remove_buttons={}

        self.paths_to_scan_from_dialog=[]

        self.current_folder_items_dict = {}

        signal(SIGINT, lambda a, k : self.handle_sigint())

        self.tree_children={}
        self.tree_children_sub={} #only groups_tree has sub children

        self.two_dots_condition = lambda path : Path(path)!=Path(path).parent if path else False

        self.tagged=set()
        self.tagged_add=self.tagged.add
        self.tagged_discard=self.tagged.discard

        self.current_folder_items_tagged_discard=self.current_folder_items_tagged.discard
        self.current_folder_items_tagged_add=self.current_folder_items_tagged.add

        self.operation_mode = MODE_HASH
        ####################################################################
        if TkVersion<9.0:
            try:
                self_main = self.main = TkinterDnD.Tk()
                self_main.drop_target_register(DND_FILES)
                self_main.dnd_bind('<<Drop>>', lambda e: self.main_drop(e.data) )
            except Exception as dnd_e:
                print("DND1 ERROR:",dnd_e)
        else:
            self_main = self.main = Tk()

        self.main_config = self.main.config

        self_main.title(f'Dude (DUplicates DEtector) {VER_TIMESTAMP}')
        self_main.protocol("WM_DELETE_WINDOW", self.delete_window_wrapper)
        self_main.withdraw()

        ####################################
        self.themes_combos={}

        themes_names= ['Clam', 'Alt']
        if windows:
            themes_names = ['Vista','Winnative'] + themes_names

        for name in themes_names:
            for darkness,darknesscode in (('',0),('Dark',1)):
                if name=='Vista' and darknesscode==1:
                    continue
                full_name = name + ((' ' + darkness) if darknesscode else '')
                self.themes_combos[full_name]=name.lower(),darknesscode

        self.default_theme='vista' if windows else 'clam'

        configured_theme=self.cfg_get(CFG_THEME)
        if configured_theme not in self.themes_combos:
            configured_theme=next(
                (label for label,(name,darkness) in self.themes_combos.items()
                 if name==self.default_theme and not darkness),
                next(iter(self.themes_combos)),
            )
        self.current_theme_label=configured_theme
        _,black_theme=self.themes_combos[configured_theme]

        if black_theme:
            self.bg_content='black'
            self.fg_content='white'
        else:
            self.bg_content='white'
            self.fg_content='black'

        self.preview = preview = Toplevel(self_main,takefocus=False)
        preview_bind = preview.bind
        preview.minsize(200,200)

        try:
            preview.attributes('-type', 'dialog')
        except:
            pass

        preview.transient(self_main)

        preview.withdraw()
        preview.update()
        preview.protocol("WM_DELETE_WINDOW", self.hide_preview)

        preview_frame_txt=self.preview_frame_txt=Frame(preview)

        preview_bind('F11', lambda event : self.hide_preview() )
        preview_bind('<FocusIn>', lambda event : self.preview_focusin() )
        preview_bind('<Configure>', self.preview_conf)

        ####################################
        preview_frame_txt.grid_columnconfigure(0, weight=1)
        preview_frame_txt.grid_rowconfigure(0, weight=1)

        self.preview_text = Text(preview_frame_txt, bg=self.bg_content,fg=self.fg_content,relief='groove',bd=2,wrap='none')
        self.preview_text.grid(row=0,column=0,sticky='news')

        self.preview_text_vbar = Scrollbar(preview_frame_txt, orient='vertical', command=self.preview_text.yview)
        self.preview_text_vbar.grid(row=0,column=1,sticky='ns')

        self.preview_text_hbar = Scrollbar(preview_frame_txt, orient='horizontal', command=self.preview_text.xview)
        self.preview_text_hbar.grid(row=1,column=0,sticky='we')

        self.preview_text.config(yscrollcommand=self.preview_yscrollcommand, xscrollcommand=self.preview_xscrollcommand)

        ####################################
        self.preview_label_txt=Label(preview,relief='groove',bd=2,anchor='w')
        self.preview_label_txt_configure = self.preview_label_txt.configure

        self.preview_label_img=Label(preview,bd=2,anchor='nw')
        self.preview_label_img_configure = self.preview_label_img.configure

        self.preview_label_txt.pack(fill='x',side='top',anchor='nw')
        self.preview_label_img.pack(fill='both',side='top',anchor='nw')
        preview_frame_txt.pack(fill='both',side='top',anchor="nw",expand=1)

        self.main_update = self_main.update
        self.main_update()

        self_main.minsize(800, 600)

        if self_main.winfo_screenwidth()>=1600 and self_main.winfo_screenheight()>=1024:
            self_main.geometry('1200x800')
        elif self_main.winfo_screenwidth()>=1200 and self_main.winfo_screenheight()>=800:
            self_main.geometry('1024x768')

        self_ico = self.ico = { img:PhotoImage(data = img_data) for img,img_data in dude_image.items() }

        self.icon_nr={ i:self_ico[str(i+1)] for i in range(self.MAX_PATHS) }

        hg_indices=('01','02','03','04','05','06','07','08', '11','12','13','14','15','16','17','18', '21','22','23','24','25','26','27','28', '31','32','33','34','35','36','37','38',)
        self.hg_ico={ i:self_ico[str('hg'+j)] for i,j in enumerate(hg_indices) }
        self.hg_ico_len = len(self.hg_ico)

        self.icon_softlink_target=self_ico['softlink_target']
        self.icon_softlink_dir_target=self_ico['softlink_dir_target']

        self.ico_dude = self_ico['dude']
        self.ico_dude_small = self_ico['dude_small']

        self.ico_folder = self_ico['folder']
        self.ico_hardlink = self_ico['hardlink']
        self.ico_softlink = self_ico['softlink']
        self.ico_softlink_dir = self_ico['softlink_dir']
        self.ico_left = self_ico['left']
        self.ico_right = self_ico['right']
        self.ico_warning = self_ico['warning']
        self.ico_search_text = self_ico['search_text']
        self.ico_empty = self_ico['empty']
        self.ico_drive = self_ico['drive']
        self.ico_recent = self_ico['recent']

        self.main_icon_tuple = (self.ico_dude,self.ico_dude_small)

        self_main.iconphoto(True, *self.main_icon_tuple)
        preview.iconphoto(True, *self.main_icon_tuple)

        self.MARK='M'
        self.NOTAG='N'
        self.UPDIR='0'
        self.DIR='1'
        self.DIRLINK='2'
        self.LINK='3'
        self.FILE='4'
        self.SINGLE='5'
        self.SINGLEHARDLINKED='6'
        self.HASH_GROUP='C'

        self_main_bind = self_main.bind

        #self.defaultFont = font.nametofont("TkDefaultFont")
        #self.defaultFont.configure(family="Monospace regular",size=8,weight=font.BOLD)
        #self.defaultFont.configure(family="Monospace regular",size=10)
        #self_main.option_add("*Font", self.defaultFont)

        self.tooltip = Toplevel(self_main)
        self.tooltip_withdraw = self.tooltip.withdraw
        self.tooltip_withdraw()
        self.tooltip_deiconify = self.tooltip.deiconify
        self.tooltip_wm_geometry = self.tooltip.wm_geometry
        self.main_wm_geometry = self.main.wm_geometry

        self.tooltip.wm_overrideredirect(True)
        self.tooltip_lab=Label(self.tooltip, justify='left', background="#ffffe0", relief='solid', borderwidth=0, wraplength = 1200)
        self.tooltip_lab.pack(ipadx=1)
        self.tooltip_lab_configure = self.tooltip_lab.configure

        ####################################################################
        self.ttk_style = Style()
        try:
            self.apply_theme(self.current_theme_label)
        except Exception as e:
            print("cannot set theme - setting default")
            print(e)
            self.cfg.set(CFG_THEME,self.default_theme)
            sys_exit(1)

        bg_color = self.bg_color
        self.menubar = Frame(self_main,bg=bg_color,bd=0,relief='flat')
        self.menubar.pack(side='top',fill='x')
        #######################################################################

        self_widget_leave = self.widget_leave
        self_tree_configure = self.tree_configure
        self_motion_on_folder_tree = self.motion_on_folder_tree
        self_motion_on_groups_tree = self.motion_on_groups_tree

        self.my_next_dict={}
        self.my_prev_dict={}

        self.tooltip_message={}

        self.menubar_config = self.menubar.config
        self.menubar_cget = self.menubar.cget
        self.menu_button_by_id={}
        self.menubar_entryconfig = lambda menu_id,**kwargs : self.menu_button_by_id[menu_id].configure(**kwargs)
        self.menubar_norm = lambda x : self.menubar_entryconfig(x, state="normal")
        self.menubar_disable = lambda x : self.menubar_entryconfig(x, state="disabled")
        self.toolbar_buttons={}

        self.paned = PanedWindow(self_main,orient='vertical',relief='sunken',showhandle=0,bd=0,bg=bg_color,sashwidth=2,sashrelief='flat')
        self.paned.pack(fill='both',expand=1)

        frame_groups = Frame(self.paned,bg=bg_color)
        frame_groups.pack(fill='both',expand='yes')
        self.paned.add(frame_groups)

        frame_folder = Frame(self.paned,bg=bg_color)
        frame_folder.pack(fill='both',expand='yes')
        self.paned.add(frame_folder)

        (status_frame_groups := Frame(frame_groups,bg=bg_color)).pack(side='bottom', fill='both')

        self.status_all_quant=Label(status_frame_groups,width=10,borderwidth=2,bg=bg_color,relief='groove',foreground='red',anchor='w')
        self.status_all_quant.pack(fill='both',expand=0,side='right')
        self.status_all_quant_configure = self.status_all_quant.configure

        Label(status_frame_groups,width=16,text=STR("All marked files # "),relief='groove',borderwidth=2,bg=bg_color,anchor='e').pack(fill='both',expand=0,side='right')
        self.status_all_size=Label(status_frame_groups,width=10,borderwidth=2,bg=bg_color,relief='groove',foreground='red',anchor='w')
        self.status_all_size.pack(fill='both',expand=0,side='right')
        self.status_all_size_configure=self.status_all_size.configure

        Label(status_frame_groups,width=160,text=STR('All marked files size: '),image=self.ico_empty,relief='groove',borderwidth=2,bg=bg_color,anchor='e',compound='left').pack(fill='both',expand=0,side='right')
        self.status_groups=Label(status_frame_groups,text='0',image=self.ico_empty,width=80,compound='right',borderwidth=2,bg=bg_color,relief='groove',anchor='e')
        self.status_groups_configure = self.status_groups.configure

        self.status_groups.pack(fill='both',expand=0,side='right')

        self.widget_tooltip(self.status_groups,STR('Number of groups with consideration of\n"Cross paths" or "Same directory" mode'))

        Label(status_frame_groups,width=10,text=STR('Groups: '),relief='groove',borderwidth=2,bg=bg_color,anchor='e').pack(fill='both',expand=0,side='right')

        self.status_path = Label(status_frame_groups,text='',relief='groove',borderwidth=2,bg=bg_color,anchor='w')
        self.status_path.pack(fill='both',expand=1,side='left')
        self.widget_tooltip(self.status_path,STR('The full path of a directory\nshown in the bottom panel.'))

        self.status_path_configure=self.status_path.configure
        ###############################################################################

        (status_frame_folder := Frame(frame_folder,bg=bg_color)).pack(side='bottom',fill='both')

        self.status_mode = Label(status_frame_folder,text=STR('Operation mode'),relief='groove',borderwidth=2,bg=bg_color,anchor='w',width=20)
        self.status_mode.pack(fill='both',expand=0,side='left')

        self.status_line_lab=Label(status_frame_folder,image=self_ico['expression'],compound='left',text='',borderwidth=2,bg=bg_color,relief='groove',anchor='w')
        self.status_line_lab.pack(fill='both',expand=1,side='left')
        self.status_line_lab_configure = self.status_line_lab.configure
        self.status_line_lab_update = self.status_line_lab.update

        self.status_folder_quant=Label(status_frame_folder,borderwidth=2,bg=bg_color,relief='groove',foreground='red',anchor='w',width=10)
        self.status_folder_quant.pack(fill='both',expand=0,side='right')
        self.status_folder_quant_configure=self.status_folder_quant.configure

        Label(status_frame_folder,width=16,text=STR('Marked files # '),relief='groove',borderwidth=2,bg=bg_color,anchor='e').pack(fill='both',expand=0,side='right')
        self.status_folder_size=Label(status_frame_folder,width=10,borderwidth=2,bg=bg_color,relief='groove',foreground='red',anchor='w')
        self.status_folder_size.pack(fill='both',expand=0,side='right')
        self.status_folder_size_configure=self.status_folder_size.configure

        Label(status_frame_folder,width=160,text=STR('Marked files size: '),relief='groove',borderwidth=2,bg=bg_color,anchor='e',image=self.ico_empty,compound='left').pack(fill='both',expand=0,side='right')


        self_main_unbind_class = self.main_unbind_class = self_main.unbind_class

        self_main_bind_class = self.main_bind_class = self_main.bind_class

        self_main_unbind_class('Treeview', '<KeyPress-Up>')
        self_main_unbind_class('Treeview', '<KeyPress-Down>')
        self_main_unbind_class('Treeview', '<KeyPress-Next>')
        self_main_unbind_class('Treeview', '<KeyPress-Prior>')
        self_main_unbind_class('Treeview', '<KeyPress-space>')
        self_main_unbind_class('Treeview', '<KeyPress-Return>')
        self_main_unbind_class('Treeview', '<KeyPress-Left>')
        self_main_unbind_class('Treeview', '<KeyPress-Right>')
        self_main_unbind_class('Treeview', '<Double-Button-1>')

        self_main_bind_class('Treeview','<KeyPress>', self.key_press )
        self_main_bind_class('Treeview','<KeyRelease>', self.key_release )

        self_main_bind_class('Treeview','<ButtonPress-3>', self.context_menu_show)

        self.groups_tree=Treeview(frame_groups,takefocus=True,selectmode='none',show=('tree','headings') )
        self_groups_tree = self.groups_tree

        self.groups_tree_see = self_groups_tree.see
        self.groups_tree_focus = self.groups_tree.focus

        self.tree_children[self.groups_tree]=[]

        self.org_label={}
        self_org_label = self.org_label

        self_org_label['path']=STR('Subpath')
        self_org_label['file']=STR('File')
        self_org_label['size_h']=STR('Size')
        self_org_label['instances_h']=STR('Copies')
        self_org_label['ctime_h']=STR('Change Time')

        self_groups_tree["columns"]=('pathnr','path','file','size','size_h','ctime','dev','inode','group_id','instances','instances_h','ctime_h','kind')

        self_groups_tree_column = self_groups_tree.column

        self_groups_tree_column('#0', width=120, minwidth=100, stretch='no')
        self_groups_tree_column('path', width=100, minwidth=20, stretch='yes' )
        self_groups_tree_column('file', width=100, minwidth=20, stretch='yes' )
        self_groups_tree_column('size_h', width=80, minwidth=60, stretch='yes')
        self_groups_tree_column('instances_h', width=80, minwidth=60, stretch='yes')
        self_groups_tree_column('ctime_h', width=150, minwidth=100, stretch='yes')

        self_groups_tree_heading = self_groups_tree.heading

        self_groups_tree_heading('#0',text=STR('File hash/Scan Path'),anchor='w')
        self_groups_tree_heading('path',anchor='w' )
        self_groups_tree_heading('file',anchor='w' )
        self_groups_tree_heading('size_h',anchor='w')
        self_groups_tree_heading('ctime_h',anchor='w')
        self_groups_tree_heading('instances_h',anchor='w')
        self_groups_tree_heading('size_h', text=STR('Size') + ' \u25BC')

        #bind_class breaks columns resizing
        self_groups_tree.bind('<ButtonPress-1>', self.tree_on_mouse_button_press)
        self_groups_tree.bind('<Control-ButtonPress-1>',  lambda event :self.tree_on_mouse_button_press(event,True) )
        self_main_unbind_class('Treeview', '<<TreeviewClose>>')
        self_main_unbind_class('Treeview', '<<TreeviewOpen>>')

        def mouse_scroll(event):
            if self.block_processing_stack:
                return "break"

        self_groups_tree.bind('<MouseWheel>', mouse_scroll)
        self_groups_tree.bind('<Button-4>', mouse_scroll)
        self_groups_tree.bind('<Button-5>', mouse_scroll)

        def self_groups_tree_yview(*args):
            if self.block_processing_stack:
                return "break"

            self_groups_tree.yview(*args)

        self.vsb1 = Scrollbar(frame_groups, orient='vertical', command=self_groups_tree_yview,takefocus=False)

        self_groups_tree.configure(yscrollcommand=self.vsb1.set)

        self.vsb1.pack(side='right',fill='y',expand=0)
        self_groups_tree.pack(fill='both',expand=1, side='left')

        self_groups_tree.bind('<Double-Button-1>', self.double_left_button)

        self.folder_tree=Treeview(frame_folder,takefocus=True,selectmode='none')
        self_folder_tree = self.folder_tree

        self.tree_children[self.folder_tree]=[]

        self.folder_tree_see = self_folder_tree.see

        self.folder_tree_configure = self_folder_tree.configure
        self.folder_tree_delete = self_folder_tree.delete

        self_folder_tree['columns']=('file','dev','inode','kind','group_id','size','size_h','ctime','ctime_h','instances','instances_h')

        self_folder_tree_column = self_folder_tree.column

        self_folder_tree_column('#0', width=120, minwidth=100, stretch='no')
        self_folder_tree_column('file', width=200, minwidth=20, stretch='yes')
        self_folder_tree_column('size_h', width=80, minwidth=60, stretch='yes')
        self_folder_tree_column('instances_h', width=80, minwidth=60, stretch='yes')
        self_folder_tree_column('ctime_h', width=150, minwidth=100, stretch='yes')
        self.apply_result_column_visibility()

        self_folder_tree_heading = self_folder_tree.heading

        self_folder_tree_heading('#0',text=STR('File hash'),anchor='w')
        self_folder_tree_heading('file',anchor='w')
        self_folder_tree_heading('size_h',anchor='w')
        self_folder_tree_heading('instances_h',anchor='w')
        self_folder_tree_heading('ctime_h',anchor='w')

        self.tree_index={self.groups_tree:0,self.folder_tree:1}

        for tree in (self_groups_tree,self_folder_tree):
            tree_heading = tree.heading
            for col in tree["columns"]:
                if col in self_org_label:
                    tree_heading(col,text=self_org_label[col])

        self_folder_tree_heading('file', text=STR('File') + ' \u25B2')

        self_folder_tree.bind('<MouseWheel>', mouse_scroll)
        self_folder_tree.bind('<Button-4>', mouse_scroll)
        self_folder_tree.bind('<Button-5>', mouse_scroll)

        def self_folder_tree_yview(*args):
            if self.block_processing_stack:
                return "break"

            self_folder_tree.yview(*args)

        self.vsb2 = Scrollbar(frame_folder, orient='vertical', command=self_folder_tree_yview,takefocus=False)

        self.folder_tree_configure(yscrollcommand=self.vsb2.set)

        self_folder_tree.pack(fill='both',expand=1,side='left')
        self.vsb2.pack(side='right',fill='y',expand=0)

        self_folder_tree.bind('<Double-Button-1>', self.double_left_button)

        self_groups_tree_tag_configure = self_groups_tree.tag_configure
        self_folder_tree_tag_configure = self_folder_tree.tag_configure

        self_groups_tree_tag_configure(self.NOTAG,foreground=self.fg_content)
        self_folder_tree_tag_configure(self.NOTAG,foreground=self.fg_content)
        self_groups_tree_tag_configure(self.HASH_GROUP, foreground='gray')
        self_folder_tree_tag_configure(self.LINK, foreground='darkgray')
        self_folder_tree_tag_configure(self.SINGLEHARDLINKED,foreground='darkgray')

        mark_color = self.mark_color
        folder_color = self.folder_color

        self_groups_tree_tag_configure(self.MARK, foreground = mark_color)

        self_folder_tree_tag_configure(self.DIR,foreground=folder_color,font="TkDefaultFont 10 bold")
        self_folder_tree_tag_configure(self.DIRLINK,foreground=folder_color,font="TkDefaultFont 10 bold")
        self_folder_tree_tag_configure(self.UPDIR,foreground=folder_color,font="TkDefaultFont 10 bold")

        self_folder_tree_tag_configure(self.MARK, foreground=mark_color)

        self_folder_tree_tag_configure(self.SINGLE, foreground='gray')

        #bind_class breaks columns resizing
        self_folder_tree.bind('<ButtonPress-1>', self.tree_on_mouse_button_press)
        self_folder_tree.bind('<Control-ButtonPress-1>',  lambda event :self.tree_on_mouse_button_press(event,True) )

        self.other_tree[self_folder_tree]=self_groups_tree
        self.other_tree[self_groups_tree]=self_folder_tree

        self.biggest_file_of_path={}
        self.biggest_file_of_path_id={}

        self.iid_to_size={}

        try:
            self.main_update()
            cfg_geometry=self.cfg_get('main','',section='geometry')

            if cfg_geometry:
                self_main.geometry(cfg_geometry)
            else:
                x_offset = int(0.5*(self_main.winfo_screenwidth()-self_main.winfo_width()))
                y_offset = int(0.5*(self_main.winfo_screenheight()-self_main.winfo_height()))

                self_main.geometry(f'+{x_offset}+{y_offset}')

        except Exception as e:
            self.status(str(e))
            l_error(e)
            cfg_geometry = None

        self.popup_groups = Menu(self_groups_tree, tearoff=0,bg=bg_color)
        self.popup_groups_unpost = self.popup_groups.unpost
        self.popup_groups.bind("<FocusOut>",lambda event : self.popup_groups_unpost() )

        self.popup_folder = Menu(self_folder_tree, tearoff=0,bg=bg_color)
        self.popup_folder_unpost = self.popup_folder.unpost
        self.popup_folder.bind("<FocusOut>",lambda event : self.popup_folder_unpost() )

        self_main_bind("<FocusOut>",lambda event : self.hide_tooltip() )
        self_main_bind("<FocusIn>",lambda event : self.focusin() )

        self.groups_tree.bind("<FocusOut>",lambda event :self.groups_tree_focus_out() )
        self.folder_tree.bind("<FocusOut>",lambda event :self.folder_tree_focus_out() )

        self.groups_tree.bind("<FocusIn>",lambda event :self.groups_tree_focus_in() )
        self.folder_tree.bind("<FocusIn>",lambda event :self.folder_tree_focus_in() )

        self.selected={}
        self.selected[self.groups_tree]=None
        self.selected[self.folder_tree]=None

        self.sel_full_path_to_file=None

        #######################################################################
        #scan dialog

        self_scan_dialog = self.scan_dialog=GenericDialog(
            self_main,
            self.main_icon_tuple,
            bg_color,
            'Scan',
            pre_show=self.pre_show,
            post_close=self.post_close,
            min_height=640,
        )

        self.all_rotations=BooleanVar()
        self.all_rotations.set(rotations)

        self.scan_hidden_var=BooleanVar()
        self.log_skipped_files_var=BooleanVar()

        self.operation_mode_var=IntVar()
        self.operation_mode_var.set(MODE_SIMILARITY if images else MODE_GPS if igps else MODE_HASH)

        self_scan_dialog_area_main = self_scan_dialog.area_main

        if TkVersion<9.0:
            try:
                self_scan_dialog_area_main.drop_target_register(DND_FILES)
                self_scan_dialog_area_main.dnd_bind('<<Drop>>', lambda e: self.scan_dialog_drop(e.data) )
            except Exception as dnd_e2:
                print("DND2 ERROR:",dnd_e2)

        self_scan_dialog_area_main.grid_columnconfigure(0, weight=1)
        self_scan_dialog_area_main.grid_rowconfigure(1, weight=1)

        self.scan_dialog_notebook=Notebook(
            self_scan_dialog_area_main,
            style='Dude.Scan.TNotebook',
        )
        self.scan_dialog_notebook.grid(
            row=1,column=0,sticky='news',padx=4,pady=4,columnspan=4
        )
        self.scan_targets_page=Frame(self.scan_dialog_notebook,bg=bg_color)
        self.scan_options_page=Frame(self.scan_dialog_notebook,bg=bg_color)
        self.scan_dialog_notebook.add(
            self.scan_targets_page,text=STR('Paths To scan:')
        )
        self.scan_dialog_notebook.add(
            self.scan_options_page,text=STR('Scan options')
        )
        self.scan_targets_page.grid_columnconfigure(0,weight=1)
        self.scan_targets_page.grid_rowconfigure(0,weight=1)
        self.scan_options_page.grid_columnconfigure(0,weight=1)
        self.scan_options_page.grid_rowconfigure(1,weight=1)

        if TkVersion<9.0:
            try:
                self.scan_targets_page.drop_target_register(DND_FILES)
                self.scan_targets_page.dnd_bind(
                    '<<Drop>>',lambda event: self.scan_dialog_drop(event.data)
                )
            except Exception as dnd_error:
                print("DND scan targets error:",dnd_error)

        self_scan_dialog_widget_bind = self_scan_dialog.widget.bind
        self_scan_wrapper = self.scan_wrapper

        self_scan_dialog_widget_bind('<Alt_L><a>',lambda event : self.path_to_scan_add_dialog())
        self_scan_dialog_widget_bind('<Alt_L><A>',lambda event : self.path_to_scan_add_dialog())
        self_scan_dialog_widget_bind('<Alt_L><s>',lambda event : self_scan_wrapper())
        self_scan_dialog_widget_bind('<Alt_L><S>',lambda event : self_scan_wrapper())
        self_scan_dialog_widget_bind('<Alt_L><E>',lambda event : self.exclude_mask_add_dialog())
        self_scan_dialog_widget_bind('<Alt_L><e>',lambda event : self.exclude_mask_add_dialog())

        ##############
        temp_frame = LabelFrame(self.scan_targets_page,text='',borderwidth=2,bg=bg_color,takefocus=False)
        temp_frame.grid(row=0,column=0,sticky='news',padx=4,pady=4)

        self.paths_frame=Frame(temp_frame,bg=bg_color,takefocus=False)
        self.paths_frame.grid(row=0,column=0,sticky='news',padx=2,pady=2)

        buttons_fr = Frame(temp_frame,bg=bg_color,takefocus=False)
        buttons_fr.grid(row=1,column=0,sticky='ew')
        temp_frame.grid_columnconfigure(0,weight=1)
        temp_frame.grid_rowconfigure(0,weight=1)

        Label(buttons_fr,relief='flat',text=STR('Specify manually, or drag and drop here, up to 8 paths to scan'),bg=bg_color,fg='gray').pack(side='right',pady=4,padx=4, fill='x',expand=True)


        self.add_dev_button = Menubutton(buttons_fr,width=18,image = self.ico_drive,underline=0)
        self.add_dev_button.pack(side='left',pady=4,padx=4)
        self.widget_tooltip(self.add_dev_button,STR("Select device to scan."))

        self.drives_menu = Menu(self.add_dev_button, tearoff=0,postcommand=self.set_dev_to_scan_menu)
        self.add_dev_button["menu"] = self.drives_menu

        self.add_rec_button = Menubutton(buttons_fr,width=18,image = self.ico_recent,underline=0)
        self.add_rec_button.pack(side='left',pady=4,padx=4)
        self.widget_tooltip(self.add_rec_button,STR("Select recent path to scan."))

        self.recents_menu = Menu(self.add_rec_button, tearoff=0,postcommand=self.set_rec_to_scan_menu)
        self.add_rec_button["menu"] = self.recents_menu

        self.add_path_button = Button(buttons_fr,width=18,image = self_ico['open'], command=self.path_to_scan_add_dialog,underline=0)
        self.add_path_button.pack(side='left',pady=4,padx=4)
        self.widget_tooltip(self.add_path_button,STR("Add path to scan"))

        self.paths_frame.grid_columnconfigure(1, weight=1)
        self.paths_frame.grid_rowconfigure(self.MAX_PATHS, weight=1)

        #####################
        self_paths_to_scan_entry_var = self.paths_to_scan_entry_var={}
        self.paths_to_scan_frame={}

        self_paths_frame = self.paths_frame

        self_bg_color = bg_color
        self_icon_nr = self.icon_nr

        self_paths_to_scan_frames = self.paths_to_scan_frames = {}

        self_ico_delete = self.ico['delete']
        self_path_to_scan_remove = self.path_to_scan_remove

        for row in range(self.MAX_PATHS):
            frame = self_paths_to_scan_frames[row] = Frame(self_paths_frame,bg=self_bg_color)

            Label(frame,image=self_icon_nr[row], relief='flat',bg=self_bg_color).pack(side='left',padx=2,pady=2,fill='y')

            self_paths_to_scan_entry_var[row]=StringVar()
            path_to_scan_entry = Entry(frame,textvariable=self_paths_to_scan_entry_var[row])
            path_to_scan_entry.pack(side='left',expand=1,fill='both',pady=1)
            path_to_scan_entry.bind("<KeyPress-Return>", lambda event : self_scan_wrapper())

            remove_path_button=Button(frame,image=self_ico_delete,command=lambda row=row: self_path_to_scan_remove(row),width=3)
            remove_path_button.pack(side='right',padx=2,pady=1,fill='y')

            self.widget_tooltip(remove_path_button,STR('Remove path from list.'))

        ##############
        self.exclude_regexp_scan=BooleanVar()

        general_options_frame=LabelFrame(
            self.scan_options_page,
            text=STR('General options'),
            borderwidth=2,
            bg=bg_color,
            takefocus=False,
        )
        general_options_frame.grid(row=0,column=0,sticky='ew',padx=4,pady=4)

        Checkbutton(
            general_options_frame,
            text=' ' + STR('Include hidden files / folders in scan'),
            variable=self.scan_hidden_var,
        ).grid(row=0,column=0,sticky='wens',padx=3,pady=2)
        log_skipped_check=Checkbutton(
            general_options_frame,
            text=' ' + STR('log skipped files'),
            variable=self.log_skipped_files_var,
        )
        log_skipped_check.grid(row=1,column=0,sticky='wens',padx=3,pady=2)
        self.widget_tooltip(log_skipped_check,STR('TOOLTIP_SKIP'))

        temp_frame2 = LabelFrame(self.scan_options_page,text=STR('Exclude from scan:'),borderwidth=2,bg=bg_color,takefocus=False)
        temp_frame2.grid(row=1,column=0,sticky='news',padx=4,pady=4)
        temp_frame2.grid_columnconfigure(0,weight=1)
        temp_frame2.grid_rowconfigure(0,weight=1)

        self.exclude_frame=Frame(temp_frame2,bg=bg_color,takefocus=False)
        self.exclude_frame.grid(row=0,column=0,sticky='news',padx=2,pady=2)

        buttons_fr2 = Frame(temp_frame2,bg=bg_color,takefocus=False)
        buttons_fr2.grid(row=1,column=0,sticky='ew')

        self.add_exclude_button_dir = Button(buttons_fr2,width=18,image = self_ico['open'],command=self.exclude_mask_add_dir)
        self.add_exclude_button_dir.pack(side='left',pady=4,padx=4)
        self.widget_tooltip(self.add_exclude_button_dir,STR("Add path as exclude expression ..."))

        self.add_exclude_button = Button(buttons_fr2,width=18,image= self_ico['expression'],command=self.exclude_mask_add_dialog,underline=4)

        tooltip_string = STR('TOOLTIP_EXCLUDE_1') + ( STR('TOOLTIP_EXCLUDE_WIN') if windows else STR('TOOLTIP_EXCLUDE_LIN') )
        self.widget_tooltip(self.add_exclude_button,tooltip_string)

        self.add_exclude_button.pack(side='left',pady=4,padx=4)

        Checkbutton(buttons_fr2,text=' ' + STR('treat as a regular expression'),variable=self.exclude_regexp_scan,command=self.exclude_regexp_set).pack(side='left',pady=4,padx=4)

        self.exclude_frame.grid_columnconfigure(1, weight=1)
        ##############

        self.file_min_size_check_var = BooleanVar()
        self.file_max_size_check_var = BooleanVar()

        self.file_min_size_var = StringVar()
        self.file_max_size_var = StringVar()

        self.file_min_size_var.set(size_min_str)
        self.file_max_size_var.set(size_max_str)

        self.file_min_size_check_var.set(bool(size_min_str))
        self.file_max_size_check_var.set(bool(size_max_str))

        operation_mode_frame = LabelFrame(self_scan_dialog_area_main,text=STR('Operation mode'),borderwidth=2,bg=bg_color,takefocus=False)
        operation_mode_frame.grid(row=0,column=0,sticky='news',padx=4,pady=4,columnspan=4)

        hash_button = Radiobutton(operation_mode_frame,text=STR('File hash'),variable=self.operation_mode_var,value=MODE_HASH,command=self.operation_mode_change )
        hash_button.grid(row=0,column=0,sticky='news',padx=8,pady=3)

        self.widget_tooltip(hash_button,STR('TOOLTIP_FILE_HASH'))

        similarity_button = Radiobutton(operation_mode_frame,text=STR('Images similarity') + '      ',variable=self.operation_mode_var,value=MODE_SIMILARITY,command=self.operation_mode_change )
        similarity_button.grid(row=0,column=1,sticky='news',padx=8,pady=3)

        self.widget_tooltip(similarity_button,STR("TOOLTIP_SIMILARITY"))

        gps_button = Radiobutton(operation_mode_frame,text=STR('Images GPS data proximity'),variable=self.operation_mode_var,value=MODE_GPS,command=self.operation_mode_change )
        gps_button.grid(row=0,column=2,sticky='news',padx=8,pady=3)

        self.widget_tooltip(gps_button,STR('TOOLTIP_GPS'))

        operation_mode_frame.grid_columnconfigure( (0,1,2), weight=1, uniform=2)

        file_size_limits_frame=Frame(general_options_frame,bg=bg_color)
        file_size_limits_frame.grid(row=2,column=0,sticky='ew',padx=3,pady=4)
        file_size_limits_frame.grid_columnconfigure((0,1),weight=1,uniform='file_size_limits')

        file_min_frame=Frame(file_size_limits_frame,bg=bg_color)
        file_min_frame.grid(row=0,column=0,sticky='ew')
        file_min_frame.grid_columnconfigure(1,weight=1)

        self.file_min_check = Checkbutton(file_min_frame, text=STR('Min size:'), variable=self.file_min_size_check_var,command=self.use_size_min_change_file)
        self.file_min_check.grid(row=0,column=0,pady=4,sticky='wens')

        self.file_min_Entry = Entry(file_min_frame, textvariable=self.file_min_size_var,width=10)
        self.file_min_Entry.grid(row=0,column=1,sticky='news',padx=2,pady=2)

        file_max_frame=Frame(file_size_limits_frame,bg=bg_color)
        file_max_frame.grid(row=0,column=1,sticky='ew')
        file_max_frame.grid_columnconfigure(1,weight=1)

        self.file_max_check = Checkbutton(file_max_frame, text=STR('Max size:'), variable=self.file_max_size_check_var,command=self.use_size_max_change_file)
        self.file_max_check.grid(row=0,column=0,pady=4,sticky='wens')

        self.file_max_Entry = Entry(file_max_frame, textvariable=self.file_max_size_var,width=10)
        self.file_max_Entry.grid(row=0,column=1,sticky='news',padx=2,pady=2)

        size_label_column_width=max(
            self.file_min_check.winfo_reqwidth(),
            self.file_max_check.winfo_reqwidth(),
        )
        file_min_frame.grid_columnconfigure(0,minsize=size_label_column_width)
        file_max_frame.grid_columnconfigure(0,minsize=size_label_column_width)

        general_options_frame.grid_columnconfigure(0,weight=1)

        size_min_tooltip = STR('TOOLTIP_MIN_SIZE')
        size_max_tooltip = STR('TOOLTIP_MAX_SIZE')
        self.widget_tooltip(self.file_min_check,size_min_tooltip)
        self.widget_tooltip(self.file_min_Entry,size_min_tooltip)

        self.widget_tooltip(self.file_max_check,size_max_tooltip)
        self.widget_tooltip(self.file_max_Entry,size_max_tooltip)


        temp_frame3 = LabelFrame(self.scan_options_page,text=STR('Similarity mode options'),borderwidth=2,bg=bg_color,takefocus=False)
        temp_frame3.grid(row=3,column=0,sticky='new',padx=4,pady=4)

        sf_par3=Frame(temp_frame3,bg=bg_color)
        sf_par3.pack(fill='both',expand=True,side='top')

        sf_par4=Frame(temp_frame3,bg=bg_color)
        sf_par4.pack(fill='both',expand=True,side='top')

        self.similarity_distance_var = IntVar()
        self.similarity_distance_var.set(idivergence)

        self.similarity_distance_var_lab = StringVar()
        self.image_min_size_var = StringVar()
        self.image_max_size_var = StringVar()

        self.image_min_size_check_var = BooleanVar()
        self.image_max_size_check_var = BooleanVar()

        self.image_min_size_var.set(imin)
        self.image_max_size_var.set(imax)

        self.image_min_size_check_var.set(bool(imin))
        self.image_max_size_check_var.set(bool(imax))

        self.similarity_hsize_var = IntVar()
        self.similarity_hsize_varx2 = IntVar()
        self.similarity_hsize_var_lab = StringVar()
        self.similarity_hsize_var.set(ihash//2)
        self.similarity_hsize_varx2.set(ihash)

        similarity_hsize_frame = LabelFrame(sf_par3,text=STR('Hash size'),borderwidth=2,bg=bg_color,takefocus=False)
        similarity_hsize_frame.grid(row=0,column=0,padx=2,sticky='news')

        self.similarity_hsize_scale = Scale(similarity_hsize_frame, variable=self.similarity_hsize_var, orient='horizontal',from_=2, to=16,command=lambda x : self.hsize_val_set(),style="TScale",length=160)
        self.similarity_hsize_scale.grid(row=0,column=1,padx=4,sticky='ew')

        self.similarity_hsize_label_val = Label(similarity_hsize_frame, textvariable=self.similarity_hsize_var_lab,bg=bg_color,width=3,height=1,relief='flat')
        self.similarity_hsize_label_val.grid(row=0,column=2,padx=2)
        self.hsize_val_set()

        similarity_hsize_frame.grid_columnconfigure(1, weight=1)

        hash_tooltip = STR('TOOLTIP_HASH')
        self.widget_tooltip(self.similarity_hsize_scale,hash_tooltip)
        self.widget_tooltip(self.similarity_hsize_label_val,hash_tooltip)

        similarity_distance_frame = LabelFrame(sf_par3,text=STR('Relative divergence'),borderwidth=2,bg=bg_color,takefocus=False)
        similarity_distance_frame.grid(row=0,column=1,padx=2,sticky='news')

        self.similarity_distance_scale = Scale(similarity_distance_frame, variable=self.similarity_distance_var, orient='horizontal',from_=0, to=9,command=lambda x : self.distance_val_set(),style="TScale",length=160)
        self.similarity_distance_scale.grid(row=0,column=1,padx=4,sticky='ew')

        self.similarity_distance_label_val = Label(similarity_distance_frame, textvariable=self.similarity_distance_var_lab,bg=bg_color,width=3,height=1,relief='flat')
        self.similarity_distance_label_val.grid(row=0,column=2,padx=2)

        similarity_distance_frame.grid_columnconfigure(1, weight=1)

        div_tooltip = STR('TOOLTIP_DIV')
        self.widget_tooltip(self.similarity_distance_scale,div_tooltip)
        self.widget_tooltip(self.similarity_distance_label_val,div_tooltip)

        size_range_frame = LabelFrame(sf_par3,text=STR('Image size range (pixels)'),borderwidth=2,bg=bg_color,takefocus=False)
        size_range_frame.grid(row=2,column=0,padx=2,sticky='news',columnspan=2)

        self.image_min_check = Checkbutton(size_range_frame, text = STR('Min:') , variable=self.image_min_size_check_var,command=self.use_size_min_change)
        self.image_min_check.grid(row=0,column=0,padx=4,pady=4, sticky='wens')

        self.image_min_Entry = Entry(size_range_frame, textvariable=self.image_min_size_var,width=10)
        self.image_min_Entry.grid(row=0,column=1,sticky='news',padx=2,pady=2)

        self.image_min_Space = Label(size_range_frame)
        self.image_min_Space.grid(row=0,column=2,sticky='news',padx=2,pady=2)


        self.image_max_check = Checkbutton(size_range_frame, text = STR('Max:') , variable=self.image_max_size_check_var,command=self.use_size_max_change)
        self.image_max_check.grid(row=0,column=3,padx=4,pady=4, sticky='wens')

        self.image_max_Entry = Entry(size_range_frame, textvariable=self.image_max_size_var,width=10)
        self.image_max_Entry.grid(row=0,column=4,sticky='news',padx=2,pady=2)

        self.image_min_Space = Label(size_range_frame)
        self.image_min_Space.grid(row=0,column=5,sticky='news',padx=2,pady=2)

        size_range_frame.grid_columnconfigure((2,5), weight=1)


        min_tooltip = STR('TOOLTIP_MIN_IMAGE')
        max_tooltip = STR('TOOLTIP_MAX_IMAGE')
        self.widget_tooltip(self.image_min_check,min_tooltip)
        self.widget_tooltip(self.image_min_Entry,min_tooltip)

        self.widget_tooltip(self.image_max_check,max_tooltip)
        self.widget_tooltip(self.image_max_Entry,max_tooltip)

        self.all_rotations_check = Checkbutton(sf_par3, text = STR('Check all rotations') , variable=self.all_rotations)
        self.all_rotations_check.grid(row=3,column=0,padx=4,pady=4, columnspan=4, sticky='wens')

        self.widget_tooltip(self.all_rotations_check,STR('TOOLTIP_ALL_ROTATIONS'))

        self.distance_val_set()
        self.operation_mode_change()

        sf_par3.grid_columnconfigure((0,1), weight=1)

        self.scan_button = Button(self_scan_dialog.area_buttons,width=12,text=STR("Scan"),image=self_ico['scan'],compound='left',command=self_scan_wrapper,underline=0)
        self.scan_button.pack(side='right',padx=4,pady=4)

        self.scan_cancel_button = Button(self_scan_dialog.area_buttons,width=12,text=STR("Cancel"),image=self_ico['cancel'],compound='left',command=self.scan_dialog_hide_wrapper,underline=0)
        self.scan_cancel_button.pack(side='left',padx=4,pady=4)

        self_scan_dialog.focus=self.scan_cancel_button

        #######################################################################

        self.info_dialog_on_mark={}
        self.info_dialog_on_find={}

        def file_cascade_post():
            self.hide_tooltip()
            self.popup_groups_unpost()
            self.popup_folder_unpost()

            item_actions_state=('disabled','normal')[self.sel_item is not None]

            self.file_cascade.delete(0,'end')
            if not self.block_processing_stack:
                self_file_cascade_add_command = self.file_cascade.add_command
                self_file_cascade_add_separator = self.file_cascade.add_separator

                item_actions_state=('disabled','normal')[self.sel_item is not None]
                self_file_cascade_add_command(label = STR('Scan') + ' ...',command = self.scan_dialog_show, accelerator="S",image = self_ico['scan'],compound='left')
                if windows:
                    self_file_cascade_add_separator()
                    self_file_cascade_add_command(
                        label=STR('Add "Scan with DUDE" to Windows Explorer'),
                        command=self.register_windows_context_menu,
                    )
                    self_file_cascade_add_command(
                        label=STR('Remove "Scan with DUDE" from Windows Explorer'),
                        command=self.unregister_windows_context_menu,
                    )
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Settings') + ' ...',command=lambda : self.get_settings_dialog().show(), accelerator="F2",image = self_ico['settings'],compound='left')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Show/Update Preview'),  command = self.show_preview,accelerator='F9',image = self.ico_empty,compound='left',state=('disabled','normal')[bool(not self.cfg_get_bool(CFG_KEY_PREVIEW_AUTO_UPDATE) or not self.preview_shown )])
                self_file_cascade_add_command(label = STR('Hide Preview window'),  command = self.hide_preview,accelerator='F11',image = self.ico_empty,compound='left',state=('disabled','normal')[self.preview_shown])
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Remove empty folders in specified directory ...'),command=self.empty_folder_remove_ask,image = self.ico_empty,compound='left')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Save CSV'),command = self.csv_save,state=item_actions_state,image = self.ico_empty,compound='left')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Erase Cache'),command = self.cache_clean,image = self.ico_empty,compound='left')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Exit'),command = self.exit,image = self_ico['exit'],compound='left')

        self.file_button=TkMenubutton(
            self.menubar,
            text=STR('File'),
            width=6,
            bg=bg_color,
            activebackground=self.menu_active_bg_color,
            fg='black',
            activeforeground=self.menu_active_fg_color,
            relief='flat',
            bd=0,
            padx=5,
            pady=2,
            underline=0,
            takefocus=False,
        )
        self.file_button.pack(side='left')
        self.menu_button_by_id['file']=self.file_button
        self.file_cascade=Menu(
            self.file_button,
            tearoff=0,
            bg=bg_color,
            fg='black',
            activebackground=self.menu_active_bg_color,
            activeforeground=self.menu_active_fg_color,
            postcommand=file_cascade_post,
        )
        self.file_button.configure(menu=self.file_cascade)

        def navi_cascade_post():
            self.hide_tooltip()
            self.popup_groups_unpost()
            self.popup_folder_unpost()

            self.navi_cascade.delete(0,'end')
            if not self.block_processing_stack:
                item_actions_state=('disabled','normal')[self.sel_item is not None]

                self_navi_cascade_add_command = self.navi_cascade.add_command
                self_navi_cascade_add_separator = self.navi_cascade.add_separator

                self_navi_cascade_add_command(label = STR('Go to dominant group (by size sum)'),command = lambda : self.goto_max_group(1), accelerator="F7",state=item_actions_state, image = self_ico['dominant_size'],compound='left')
                self_navi_cascade_add_command(label = STR('Go to dominant group (by quantity)'),command = lambda : self.goto_max_group(0), accelerator="F8",state=item_actions_state, image = self_ico['dominant_quant'],compound='left')
                self_navi_cascade_add_separator()
                self_navi_cascade_add_command(label = STR('Go to dominant folder (by size sum)'),command = lambda : self.goto_max_folder(1),accelerator="F5",state=item_actions_state, image = self_ico['dominant_size'],compound='left')
                self_navi_cascade_add_command(label = STR('Go to dominant folder (by quantity)'),command = lambda : self.goto_max_folder(0), accelerator="F6",state=item_actions_state, image = self_ico['dominant_quant'],compound='left')
                self_navi_cascade_add_separator()
                self_navi_cascade_add_command(label = STR('Go to next marked file')       ,command = lambda : self.goto_next_mark_menu(1,0),accelerator="Right",state=item_actions_state, image = self_ico['next_marked'],compound='left')
                self_navi_cascade_add_command(label = STR('Go to previous marked file')   ,command = lambda : self.goto_next_mark_menu(-1,0), accelerator="Left",state=item_actions_state, image = self_ico['prev_marked'],compound='left')
                self_navi_cascade_add_separator()
                self_navi_cascade_add_command(label = STR('Go to next not marked file')       ,command = lambda : self.goto_next_mark_menu(1,1),accelerator="Shift+Right",state=item_actions_state, image = self_ico['next_unmarked'],compound='left')
                self_navi_cascade_add_command(label = STR('Go to previous not marked file')   ,command = lambda : self.goto_next_mark_menu(-1,1), accelerator="Shift+Left",state=item_actions_state, image = self_ico['prev_unmarked'],compound='left')

                #self_navi_cascade_add_separator()
                #self_navi_cascade_add_command(label = 'Go to dominant folder (by duplicates/other files size ratio)',command = lambda : self.goto_max_folder(1,1),accelerator="Backspace",state=item_actions_state)
                #self_navi_cascade_add_command(label = 'Go to dominant folder (by duplicates/other files quantity ratio)',command = lambda : self.goto_max_folder(0,1), accelerator="Ctrl+Backspace",state=item_actions_state)

        self.navigation_button=TkMenubutton(
            self.menubar,
            text=STR('Navigation'),
            width=10,
            bg=bg_color,
            activebackground=self.menu_active_bg_color,
            fg='black',
            activeforeground=self.menu_active_fg_color,
            relief='flat',
            bd=0,
            padx=5,
            pady=2,
            underline=0,
            takefocus=False,
        )
        self.navigation_button.pack(side='left')
        self.menu_button_by_id['navigation']=self.navigation_button
        self.navi_cascade=Menu(
            self.navigation_button,
            tearoff=0,
            bg=bg_color,
            fg='black',
            activebackground=self.menu_active_bg_color,
            activeforeground=self.menu_active_fg_color,
            postcommand=navi_cascade_post,
        )
        self.navigation_button.configure(menu=self.navi_cascade)

        def help_cascade_post():
            self.hide_tooltip()
            self.popup_groups_unpost()
            self.popup_folder_unpost()

            self.help_cascade.delete(0,'end')
            if not self.block_processing_stack:

                self_help_cascade_add_command = self.help_cascade.add_command

                self_help_cascade_add_command(label = STR('About'),command=lambda : self.get_about_dialog().show(),accelerator="F1", image = self_ico['about'],compound='left')
                self_help_cascade_add_command(label = STR('License'),command=lambda : self.get_license_dialog().show(), image = self_ico['license'],compound='left')

        self.help_button=TkMenubutton(
            self.menubar,
            text=STR('Help'),
            width=6,
            bg=bg_color,
            activebackground=self.menu_active_bg_color,
            fg='black',
            activeforeground=self.menu_active_fg_color,
            relief='flat',
            bd=0,
            padx=5,
            pady=2,
            underline=0,
            takefocus=False,
        )
        self.help_button.pack(side='left')
        self.menu_button_by_id['help']=self.help_button
        self.help_cascade=Menu(
            self.help_button,
            tearoff=0,
            bg=bg_color,
            fg='black',
            activebackground=self.menu_active_bg_color,
            activeforeground=self.menu_active_fg_color,
            postcommand=help_cascade_post,
        )
        self.help_button.configure(menu=self.help_cascade)

        Separator(self.menubar,orient='vertical').pack(
            side='left',
            fill='y',
            padx=4,
            pady=3,
        )

        def add_toolbar_button(key,image,tooltip,command,side='left',shortcut=None):
            button=Button(
                self.menubar,
                image=image,
                command=command,
                style='Toolbutton',
                padding=1,
                takefocus=False,
            )
            button.pack(side=side,padx=1,pady=1)
            self.toolbar_buttons[key]=button
            tooltip_text=STR(tooltip)
            if shortcut:
                tooltip_text+=f'\n{shortcut}'
            self.widget_tooltip(button,tooltip_text)
            return button

        add_toolbar_button(
            'scan',
            self.ico['scan'],
            'Scan',
            self.scan_dialog_show,
            shortcut='S',
        )
        add_toolbar_button(
            'save_csv',
            self.ico_empty,
            'Save CSV',
            self.csv_save,
        )

        add_toolbar_button(
            'settings',
            self.ico['settings'],
            'Settings',
            lambda: self.get_settings_dialog().show(),
            side='right',
            shortcut='F2',
        )
        add_toolbar_button(
            'license',
            self.ico['license'],
            'License',
            lambda: self.get_license_dialog().show(),
            side='right',
        )
        add_toolbar_button(
            'about',
            self.ico['about'],
            'About',
            lambda: self.get_about_dialog().show(),
            side='right',
            shortcut='F1',
        )
        self.toolbar_refresh()

        #######################################################################
        self.reset_sels()

        self.REAL_SORT_COLUMN={}
        self_REAL_SORT_COLUMN = self.REAL_SORT_COLUMN
        self_REAL_SORT_COLUMN['path'] = 'path'
        self_REAL_SORT_COLUMN['file'] = 'file'
        self_REAL_SORT_COLUMN['size_h'] = 'size'
        self_REAL_SORT_COLUMN['ctime_h'] = 'ctime'
        self_REAL_SORT_COLUMN['instances_h'] = 'instances'

        #self_folder_tree['columns']=('file','dev','inode','kind','group_id','size','size_h','ctime','ctime_h','instances','instances_h')
        self.REAL_SORT_COLUMN_INDEX={}
        self_REAL_SORT_COLUMN_INDEX = self.REAL_SORT_COLUMN_INDEX

        self_REAL_SORT_COLUMN_INDEX['path'] = 0
        self_REAL_SORT_COLUMN_INDEX['file'] = 1
        self_REAL_SORT_COLUMN_INDEX['size_h'] = 6
        self_REAL_SORT_COLUMN_INDEX['ctime_h'] = 8
        self_REAL_SORT_COLUMN_INDEX['instances_h'] = 10

        self.REAL_SORT_COLUMN_IS_NUMERIC={}
        self_REAL_SORT_COLUMN_IS_NUMERIC = self.REAL_SORT_COLUMN_IS_NUMERIC

        self_REAL_SORT_COLUMN_IS_NUMERIC['path'] = False
        self_REAL_SORT_COLUMN_IS_NUMERIC['file'] = False
        self_REAL_SORT_COLUMN_IS_NUMERIC['size_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['ctime_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['instances_h'] = True

        self.column_sort_last_params={}
        #colname,sort_index,is_numeric,reverse,updir_code,dir_code,non_dir_code

        self.column_sort_last_params[self_groups_tree]=self.column_groups_sort_params_default=('size_h',self_REAL_SORT_COLUMN_INDEX['size_h'],self_REAL_SORT_COLUMN_IS_NUMERIC['size_h'],1,2,1,0)
        self.column_sort_last_params[self_folder_tree]=('file',self_REAL_SORT_COLUMN_INDEX['file'],self_REAL_SORT_COLUMN_IS_NUMERIC['file'],0,0,1,2)

        self.groups_show()

        #######################################################################

        self_groups_tree.bind("<Motion>", self_motion_on_groups_tree)
        self_folder_tree.bind("<Motion>", self_motion_on_folder_tree)

        self_groups_tree.bind("<Leave>", lambda event : self_widget_leave())
        self_folder_tree.bind("<Leave>", lambda event : self_widget_leave())

        self_groups_tree.bind("<Configure>", lambda event : self_tree_configure(event.widget))
        self_folder_tree.bind("<Configure>", lambda event : self_tree_configure(event.widget))

        #######################################################################

        if paths_to_add:
            if len(paths_to_add)>self.MAX_PATHS:
                l_warning('only %s search paths allowed. Following are ignored:\n%s',self.MAX_PATHS, '\n'.join(paths_to_add[8:]))
            for path in paths_to_add[:self.MAX_PATHS]:
                if windows and path[-1]==':':
                    path += '\\'
                self.path_to_scan_add(abspath(path))

        run_scan_condition = bool(paths_to_add and not norun)

        if exclude:
            self.cfg.set(CFG_KEY_EXCLUDE,'|'.join(exclude))
            self.cfg.set_bool(CFG_KEY_EXCLUDE_REGEXP,False)
        elif exclude_regexp:
            self.cfg.set(CFG_KEY_EXCLUDE,'|'.join(exclude_regexp))
            self.cfg.set_bool(CFG_KEY_EXCLUDE_REGEXP,True)
        else:
            if run_scan_condition:
                self.cfg.set(CFG_KEY_EXCLUDE,'')

        self.exclude_regexp_scan.set(self.cfg_get_bool(CFG_KEY_EXCLUDE_REGEXP))

        self.main_locked_by_child = None

        self_main.deiconify()

        self.preview_auto_update_bool = self.cfg_get_bool(CFG_KEY_PREVIEW_AUTO_UPDATE)

        self.paned.update()
        self.paned.sash_place(0,0,self.cfg_get('sash_coord',400,section='geometry'))

        #prevent displacement
        if cfg_geometry :
            self_main.geometry(cfg_geometry)

        self.main_update()

        self.scan_dialog_show(run_scan_condition)

        self_groups_tree.focus_set()

        if self.cfg.get_bool(CFG_KEY_SHOW_PREVIEW):
            self.show_preview()

        gc_collect()
        gc_enable()

        self.processing_on()

        self_main.mainloop()
        #######################################################################



    hg_index = 0














    type_info_or_help={}



    #######################################################################
    settings_dialog_created = False

    info_dialog_on_main_created = False

    info_dialog_on_settings_created = False

    text_ask_dialog_created = False

    simple_question_dialog_created = False

    text_info_dialog_created = False

    info_dialog_on_scan_created = False

    exclude_dialog_on_scan_created = False

    progress_dialog_on_scan_created = False

    progress_dialog_on_main_created = False


    mark_dialog_on_groups_created = False

    mark_dialog_on_folder_created = False

    info_dialog_on_mark_groups_created = False

    info_dialog_on_mark_folder_created = False

    find_dialog_on_groups_created = False

    find_dialog_on_folder_created = False

    about_dialog_created = False

    license_dialog_created = False

    #########################################

        #print(f'semi_selection:{tree},{item},end')





            #self_preview.attributes('-topmost',True)
            #self_preview.after_idle(self_preview.attributes,'-topmost',False)

        #self.popup_groups_unpost()
        #self.popup_folder_unpost()

    tooltip_show_after_groups=''
    tooltip_show_after_folder=''
    tooltip_show_after_widget=''

    rows_offset={}














    status_curr_text='-'



    status=gui_navigation.GuiNavigationMixin.status_main_win if windows else gui_navigation.GuiNavigationMixin.status_main

    menu_state_stack=[]
    menu_state_stack_pop = menu_state_stack.pop
    menu_state_stack_append = menu_state_stack.append


        #self.menubar.update()



        #self.main.destroy()

    find_result=()
    find_params_changed=True

    find_by_tree={}
    find_by_tree_re={}






    find_result_index=0
    find_tree=''
    find_dialog_shown=False
    use_reg_expr_prev=''
    find_expression_prev=''





    KEY_DIRECTION={}
    KEY_DIRECTION['Prior']=-1
    KEY_DIRECTION['Next']=1
    KEY_DIRECTION['Home']=0
    KEY_DIRECTION['End']=-1

    reftuple1=('1','2','3','4','5','6','7')
    reftuple2=('exclam','at','numbersign','dollar','percent','asciicircum','ampersand')








#################################################




    preview_photo_image_cache=None









    set_full_path_to_file=gui_navigation.GuiNavigationMixin.set_full_path_to_file_win if windows else gui_navigation.GuiNavigationMixin.set_full_path_to_file_lin
















    scanning_in_progress=False



    prev_status_progress_text=''














    file_remove_callback_deque=deque()
    file_remove_callback_deque_append=file_remove_callback_deque.append



    group_remove_callback_deque=deque()
    group_remove_callback_deque_append=group_remove_callback_deque.append



    first_node={}








    current_folder_items=()
    current_folder_items_tagged=set()
    current_folder_items_tagged_clear=current_folder_items_tagged.clear




















    expr_by_tree={}
    expr_by_tree_re={}





    dominant_groups_index={0:-1,1:-1}
    dominant_groups_folder={0:-1,1:-1}

    BY_WHAT={0:"by quantity",1:"by sum size"}




    #@logwrapper






    CHECK_OK='ok_special_string'
    CHECK_ERR='error_special_string'



























if __name__ == "__main__":
    try:
        allocs, g1, g2 = gc_get_threshold()
        gc_set_threshold(100_000, g1*5, g2*10)

        DUDE_FILE = normpath(__file__)
        DUDE_DIR = dirname(DUDE_FILE)

        is_frozen = bool(getattr(sys, 'frozen', False) or "__compiled__" in globals())

        def running_in_flatpak():
            return "FLATPAK_ID" in os_environ

        DUDE_EXECUTABLE_FILE = normpath(abspath(sys.executable if is_frozen else sys.argv[0]))
        DUDE_EXECUTABLE_DIR = dirname(DUDE_EXECUTABLE_FILE)
        PORTABLE_DIR = sep.join([DUDE_EXECUTABLE_DIR,'dude.data'])

        #######################################################################

        VER_TIMESTAMP = console.get_ver_timestamp()

        p_args = console.parse_args(VER_TIMESTAMP)

        if p_args.windows_context_menu:
            p_args.paths=windows_context_menu.normalize_context_paths(p_args.paths)

        use_appdir=bool(p_args.appdirs)

        if not use_appdir:
            try:
                PORTABLE_DIR_TEST = sep.join([PORTABLE_DIR,'access.test'])
                Path(PORTABLE_DIR_TEST).mkdir(parents=True,exist_ok=False)
                rmdir(PORTABLE_DIR_TEST)
            except Exception as e_portable:
                print('Cannot store files in portable mode:',e_portable)
                use_appdir=True

        if use_appdir:
            try:
                from appdirs import user_cache_dir,user_log_dir,user_config_dir
                CACHE_DIR_DIR = user_cache_dir('dude','PJDude-%s' % VER_TIMESTAMP)
                LOG_DIR = user_log_dir('dude','PJDude')
                CONFIG_DIR = user_config_dir('dude')
            except Exception as e_import:
                print(e_import)

        else:
            CACHE_DIR_DIR = sep.join([PORTABLE_DIR,"cache-%s" % VER_TIMESTAMP])
            LOG_DIR = sep.join([PORTABLE_DIR,"logs"])
            CONFIG_DIR = PORTABLE_DIR

        #dont mix device id for different hosts in portable mode
        CACHE_DIR = sep.join([CACHE_DIR_DIR,node()])

        log_file = strftime('%Y_%m_%d_%H_%M_%S',localtime_catched(time()) ) +'.txt'
        log=abspath(p_args.log[0]) if p_args.log else LOG_DIR + sep + log_file
        #LOG_LEVEL = logging.DEBUG if p_args.debug else logging.INFO

        Path(LOG_DIR).mkdir(parents=True,exist_ok=True)

        #print('DUDE_EXECUTABLE_FILE:',DUDE_EXECUTABLE_FILE,'\nDUDE_EXECUTABLE_DIR:',DUDE_EXECUTABLE_DIR,'\nPORTABLE_DIR:',PORTABLE_DIR)
        print('log:',log)

        logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s', filename=log,filemode='w')

        l_info('DUDE %s',VER_TIMESTAMP)
        l_info('executable: %s',DUDE_EXECUTABLE_FILE)
        #l_debug('DEBUG LEVEL ENABLED')

        if not windows:
            if shutil_which("xdg-open") is not None:
                l_info("xdg-open is available")
            else:
                l_info("xdg-open is not available")

            ENV = os_environ.copy()

            LD_LIBRARY_PATH_ORIG = ENV.pop("LD_LIBRARY_PATH_ORIG", None)

            if LD_LIBRARY_PATH_ORIG is not None:
                l_info(f'{LD_LIBRARY_PATH_ORIG=}')
                ENV["LD_LIBRARY_PATH"] = LD_LIBRARY_PATH_ORIG
            else:
                l_info(f'NO LD_LIBRARY_PATH_ORIG')
                ENV.pop("LD_LIBRARY_PATH", None)

            ENV.pop("LD_PRELOAD", None)

        from numpy import __version__ as numpy_version
        from scipy import __version__ as scipy_version
        from sklearn import __version__ as sklearn_version
        from msgpack import __version__ as msgpack_version
        from zstandard import __version__ as zstandard_version
        from exifread import __version__ as exifread_version
        from imagehash import __version__ as imagehash_version
        from PIL import __version__ as pillow_version
        from pi_heif import __version__ as pi_heif_version


        try:
            distro_info=Path(path_join(DUDE_DIR,'distro.info.txt')).read_text()
        except Exception as exception_1:
            l_error(exception_1)
            distro_info = 'Error. No distro.info.txt file.'

        distro_info+= \
             "\nnumpy        " + str(numpy_version) + \
             "\nscipy        " + str(scipy_version) + \
             "\nsklearn      " + str(sklearn_version) + \
             "\nmsgpack      " + str(msgpack_version) + \
             "\nzsatndard    " + str(zstandard_version) + \
             "\nexifread     " + str(exifread_version) + \
             "\nimagehas     " + str(imagehash_version) + \
             "\npillow       " + str(pillow_version) + \
             "\npi_heif      " + str(pi_heif_version) + \
             "\n\nTclVersion   " + str(TclVersion) + \
             "\nTkVersion    " + str(TkVersion)

        l_info('distro info:\n%s',distro_info)

        dude_core = DudeCore(CACHE_DIR,logging)

        if p_args.csv:
            signal(SIGINT, lambda a, k : dude_core.handle_sigint())

            dude_core.set_paths_to_scan(p_args.paths)

            if p_args.exclude:
                set_exclude_masks_res=dude_core.set_exclude_masks(False,p_args.exclude)
            elif p_args.exclude_regexp:
                set_exclude_masks_res=dude_core.set_exclude_masks(True,p_args.exclude_regexp)
            else:
                set_exclude_masks_res=dude_core.set_exclude_masks(False,[])

            if set_exclude_masks_res:
                print(set_exclude_masks_res)
                sys.exit(2)

            run_scan_thread=Thread(target=dude_core.scan,daemon=True)
            run_scan_thread.start()

            while run_scan_thread.is_alive():
                print('Scanning ...', dude_core.info_counter,end='\r')
                sleep(0.04)

            run_scan_thread.join()

            run_hash_thread=Thread(target=dude_core.file_hash_calc,daemon=True)
            run_hash_thread.start()

            while run_hash_thread.is_alive():
                print(f'file_hash_calc...{fnumber(dude_core.info_files_done)}/{fnumber(dude_core.info_total)}                 ',end='\r')
                sleep(0.04)

            run_hash_thread.join()
            print('')
            dude_core.write_csv(p_args.csv[0])
            print('Done')

        else:
            images_mode = bool(p_args.images or p_args.ih or p_args.id or p_args.ir or p_args.imin or p_args.imax)
            #

            images_mode_tuple=[images_mode]

            if p_args.ih:
                images_mode_tuple.append(int(p_args.ih[0]))
            else:
                images_mode_tuple.append(8)

            if p_args.id:
                images_mode_tuple.append(int(p_args.id[0]))
            else:
                images_mode_tuple.append(5)

            images_mode_tuple.append(p_args.ir)

            if p_args.imin:
                images_mode_tuple.append(int(p_args.imin[0]))
            else:
                images_mode_tuple.append(0)

            if p_args.imax:
                images_mode_tuple.append(int(p_args.imax[0]))
            else:
                images_mode_tuple.append(0)

            if p_args.igps:
                images_mode_tuple.append(True)
            else:
                images_mode_tuple.append(False)


            size_min=0
            if p_args.sizemin:
                size_min_cand = str_to_bytes(p_args.sizemin[0])
                if size_min_cand == -1:
                    print(f"cannot parse sizemin value:'{p_args.sizemin[0]}'")
                    sys.exit(2)
                else:
                    size_min=p_args.sizemin[0]

            size_max=0
            if p_args.sizemax:
                size_max_cand = str_to_bytes(p_args.sizemax[0])
                if size_max_cand == -1:
                    print(f"cannot parse sizemax value:'{p_args.sizemax[0]}'")
                    sys.exit(2)
                else:
                    size_max=p_args.sizemax[0]

            Gui( getcwd(),p_args.paths,p_args.exclude,p_args.exclude_regexp,p_args.norun,images_mode_tuple,size_min,size_max )

    except Exception as e_main:
        print(e_main)
        l_error(e_main)
        sys.exit(1)
