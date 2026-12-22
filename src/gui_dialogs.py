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

import random
import re
from tkinter import Menu, TclError, Text, font as tk_font
from tkinter.ttk import Treeview

from gui_decorators import block, block_and_log, catched, logwrapper, restore_status_line

class GuiDialogsMixin:
    def get_hg_ico(self):
        self.hg_index=(self.hg_index+1) % self.hg_ico_len
        return self.hg_ico[self.hg_index]

    def use_size_min_change(self):
        self.image_min_Entry.configure(state='normal' if self.image_min_size_check_var.get() else 'disabled')

    def use_size_max_change(self):
        self.image_max_Entry.configure(state='normal' if self.image_max_size_check_var.get() else 'disabled')

    def use_size_min_change_file(self):
        self.file_min_Entry.configure(state='normal' if self.file_min_size_check_var.get() else 'disabled')

    def use_size_max_change_file(self):
        self.file_max_Entry.configure(state='normal' if self.file_max_size_check_var.get() else 'disabled')

    def operation_mode_change(self):
        operation_mode = self.operation_mode_var.get()
        if operation_mode==MODE_HASH:
            self.similarity_hsize_scale.configure(state='disabled')
            self.similarity_distance_scale.configure(state='disabled')

            self.similarity_distance_label_val.configure(state='disabled')

            self.similarity_hsize_label_val.configure(state='disabled')

            self.all_rotations_check.configure(state='disabled')
            self.image_min_Entry.configure(state='disabled')
            self.image_min_check.configure(state='disabled')
            self.image_max_check.configure(state='disabled')
            self.image_max_Entry.configure(state='disabled')
        elif operation_mode==MODE_SIMILARITY:
            self.similarity_hsize_scale.configure(state='normal')
            self.similarity_distance_scale.configure(state='normal')

            self.similarity_distance_label_val.configure(state='normal')

            self.similarity_hsize_label_val.configure(state='normal')

            self.all_rotations_check.configure(state='normal')
            self.image_min_check.configure(state='normal')
            self.image_max_check.configure(state='normal')

            self.use_size_min_change()
            self.use_size_max_change()
        elif operation_mode==MODE_GPS:
            self.similarity_hsize_scale.configure(state='disabled')
            self.similarity_distance_scale.configure(state='normal')

            self.similarity_distance_label_val.configure(state='normal')

            self.similarity_hsize_label_val.configure(state='disabled')

            self.all_rotations_check.configure(state='disabled')
            self.image_min_check.configure(state='normal')
            self.image_max_check.configure(state='normal')

            self.use_size_min_change()
            self.use_size_max_change()
        else:
            print('unknown operation_mode:',operation_mode)

        self.use_size_min_change_file()
        self.use_size_max_change_file()

    def distance_val_set(self):
        self.similarity_distance_var_lab.set(str(self.similarity_distance_var.get())[:4])

    def hsize_val_set(self):
        self.similarity_hsize_varx2.set(self.similarity_hsize_var.get()*2)
        self.similarity_hsize_var_lab.set(str(self.similarity_hsize_varx2.get()))

    def main_drop(self, data):
        self.scan_dialog_drop(data)
        self.main.after_idle(lambda : self.scan_dialog_show())

    def scan_dialog_drop(self, data):
        for path in self.main.splitlist(data):
            p_path = normpath(abspath(path))

            if path_exists(p_path):
                if isdir(p_path):
                    self.path_to_scan_add(p_path)
                else:
                    self.path_to_scan_add(dirname(p_path))
            else:
                self.get_info_dialog_on_main().show(STR('Path does not exist'),str(p_path))

    def pre_show(self,on_main_window_dialog=True,new_widget=None):
        self.processing_off(f'pre_show:{new_widget}')

        self.menubar_unpost()
        self.hide_tooltip()
        self.popup_groups_unpost()
        self.popup_folder_unpost()

        if on_main_window_dialog:
            if new_widget:
                self.main_locked_by_child=new_widget

    def post_close(self,on_main_window_dialog=True):
        if on_main_window_dialog:
            self.main_locked_by_child=None

        self.processing_on()

    @staticmethod
    def theme_variant_name(style,theme_name):
        variant_name=f'dude_{theme_name}'
        if variant_name not in style.theme_names():
            style.theme_create(variant_name,parent=theme_name)
        return variant_name

    def apply_theme(self,theme_label):
        if theme_label not in self.themes_combos:
            raise ValueError(f'Unknown theme: {theme_label}')

        style=self.ttk_style
        old_bg_color=getattr(self,'bg_color',None)
        old_bg_content=getattr(self,'bg_content',None)
        old_fg_content=getattr(self,'fg_content',None)
        theme_name,black_theme=self.themes_combos[theme_label]

        self.active_ttk_theme=self.theme_variant_name(style,theme_name)
        style.theme_use(self.active_ttk_theme)

        try:
            bg_color=style.lookup('TFrame','background')
        except TclError:
            bg_color=''
        if not bg_color:
            try:
                bg_color=self.main.cget('background')
            except TclError:
                bg_color=''
        self.bg_color=bg_color or '#d9d9d9'
        self.black_theme=black_theme

        if black_theme:
            bg_sel='gray30'
            bg_focus='dark green'
            bg_focus_off='gray30'
            self.bg_content='black'
            self.fg_content='white'
            self.mark_color='tomato'
            self.folder_color='wheat1'
        else:
            bg_sel='#AAAAAA'
            bg_focus='#90DD90'
            bg_focus_off='#90AA90'
            self.bg_content='white'
            self.fg_content='black'
            self.mark_color='red'
            self.folder_color='wheat4'

        style.configure(
            'Dude.Scan.TNotebook',
            background=self.bg_color,
            borderwidth=0,
        )
        style.configure(
            'Dude.Scan.TNotebook.Tab',
            background=self.bg_color,
            foreground='black',
        )
        style.map(
            'Dude.Scan.TNotebook.Tab',
            background=[
                ('selected',self.bg_color),
                ('active',self.bg_color),
                ('',self.bg_color),
            ],
            foreground=[
                ('selected','black'),
                ('','black'),
            ],
        )

        self.menu_active_bg_color=bg_sel
        self.menu_active_fg_color='white' if black_theme else 'black'

        self.rowhight=getattr(self,'rowhight',18)
        style.map(
            'no_focus.Treeview',
            background=[('focus',bg_focus),('selected',bg_sel),('',self.bg_content)],
        )
        style.map(
            'Treeview',
            background=[('focus',bg_focus),('selected',bg_sel),('',self.bg_content)],
        )
        style.map(
            'semi_focus.Treeview',
            background=[('focus',bg_focus),('selected',bg_focus_off),('',self.bg_content)],
        )
        style.configure(
            'Treeview',
            fieldbackground=self.bg_content,
            background=self.bg_color,
            borderwidth=0,
            rowheight=self.rowhight,
        )
        style.map(
            'TCheckbutton',
            indicatorbackground=[('disabled',self.bg_color),('','white')],
            indicatorforeground=[('disabled','darkgray'),('','black')],
            foreground=[('disabled','gray'),('','black')],
        )
        style.map(
            'TEntry',
            foreground=[('disabled','darkgray'),('','black')],
            fieldbackground=[('disabled',self.bg_color),('','white')],
        )
        style.map('TButton',fg=[('disabled','gray'),('','black')])
        style.configure('TButton',background=self.bg_color)
        style.configure(
            'Toolbutton',
            background=self.bg_color,
            foreground='black',
            font='TkDefaultFont',
            padding=1,
        )
        style.map(
            'Toolbutton',
            background=[
                ('disabled',self.bg_color),
                ('pressed',self.bg_color),
                ('active',self.bg_color),
                ('',self.bg_color),
            ],
            foreground=[('disabled','gray'),('!disabled','black')],
        )
        style.configure('TRadiobutton',background=self.bg_color)
        style.configure('TCheckbutton',background=self.bg_color)
        style.configure('TScale',background=self.bg_color)
        style.configure('TScale.slider',background=self.bg_color)
        style.configure('TScale.Horizontal.TScale',background=self.bg_color)
        style.map(
            'TEntry',
            relief=[('disabled','flat'),('','sunken')],
            borderwidth=[('disabled',0),('',2)],
        )
        style.map('TButton',relief=[('disabled','flat'),('','raised')])
        style.map('TCheckbutton',relief=[('disabled','flat'),('','sunken')])
        style.map('Treeview.Heading',relief=[('','raised')])
        style.configure('TButton',anchor='center')
        style.configure('TCheckbutton',anchor='center',padding=(4,0,4,0))
        style.configure('TMenubutton',background=self.bg_color)
        if windows:
            style.configure('TCombobox',padding=1)

        try:
            style.element_create('Treeheading.border','from','default')
        except TclError:
            pass
        try:
            style.layout('Treeview.Heading',[
                ('Treeheading.cell',{'sticky':'nswe'}),
                ('Treeheading.border',{'sticky':'nswe','children':[
                    ('Treeheading.padding',{'sticky':'nswe','children':[
                        ('Treeheading.image',{'side':'right','sticky':''}),
                        ('Treeheading.text',{'sticky':'we'}),
                    ]}),
                ]}),
            ])
        except TclError:
            pass

        style.configure(
            'Treeview.Heading',
            background=self.bg_color,
            foreground='black',
            relief='groove',
        )
        style.map(
            'Treeview.Heading',
            relief=[('active','raised'),('pressed','sunken')],
        )
        style.configure(
            'Treeview',
            background=self.bg_color,
            relief='flat',
            borderwidth=0,
        )

        visited=set()

        def refresh_widget_colors(widget):
            widget_id=str(widget)
            if widget_id in visited:
                return
            visited.add(widget_id)

            if not type(widget).__module__.endswith('.ttk'):
                for option in ('background','bg'):
                    try:
                        current_color=widget.cget(option)
                    except TclError:
                        continue
                    if current_color==old_bg_content:
                        new_color=self.bg_content
                    elif old_bg_color is not None and current_color==old_bg_color:
                        new_color=self.bg_color
                    else:
                        continue
                    try:
                        widget.configure(**{option:new_color})
                    except TclError:
                        pass
                    break

                if old_fg_content is not None:
                    for option in ('foreground','fg'):
                        try:
                            current_color=widget.cget(option)
                        except TclError:
                            continue
                        if current_color==old_fg_content:
                            try:
                                widget.configure(**{option:self.fg_content})
                            except TclError:
                                pass
                            break

            try:
                children=widget.winfo_children()
            except TclError:
                return
            for child in children:
                refresh_widget_colors(child)

        try:
            self.main.configure(background=self.bg_color)
        except TclError:
            pass
        refresh_widget_colors(self.main)
        for value in tuple(self.__dict__.values()):
            dialog_widget=getattr(value,'widget',None)
            if dialog_widget is not None:
                refresh_widget_colors(dialog_widget)
            if (
                old_bg_color is not None
                and getattr(value,'bg_color',None)==old_bg_color
            ):
                value.bg_color=self.bg_color

        for widget_name in (
            'preview',
            'preview_frame_txt',
            'preview_label_txt',
            'preview_label_img',
        ):
            widget=getattr(self,widget_name,None)
            if widget is not None:
                options={'background':self.bg_color}
                if widget_name=='preview_label_txt':
                    options['foreground']=self.fg_content
                try:
                    widget.configure(**options)
                except TclError:
                    pass

        for button_name in ('file_button','navigation_button','help_button'):
            button=getattr(self,button_name,None)
            if button is not None:
                try:
                    button.configure(
                        background=self.bg_color,
                        activebackground=self.menu_active_bg_color,
                        foreground='black',
                        activeforeground=self.menu_active_fg_color,
                    )
                except TclError:
                    pass

        updated_menus=set()

        def refresh_menu_colors(menu):
            menu_id=str(menu)
            if menu_id in updated_menus:
                return
            updated_menus.add(menu_id)
            try:
                menu.configure(
                    background=self.bg_color,
                    foreground='black',
                    activebackground=self.menu_active_bg_color,
                    activeforeground=self.menu_active_fg_color,
                )
                last_index=menu.index('end')
            except TclError:
                return
            if last_index is None:
                return
            for index in range(last_index+1):
                try:
                    if menu.type(index)=='cascade':
                        menu_path=menu.entrycget(index,'menu')
                        if menu_path:
                            refresh_menu_colors(menu.nametowidget(menu_path))
                except (TclError,KeyError):
                    continue

        for value in tuple(self.__dict__.values()):
            if isinstance(value,Menu):
                refresh_menu_colors(value)

        for tree_name in ('groups_tree','folder_tree'):
            tree=getattr(self,tree_name,None)
            if tree is None:
                continue
            try:
                tree.tag_configure(self.NOTAG,foreground=self.fg_content)
                tree.tag_configure(self.MARK,foreground=self.mark_color)
                if tree_name=='folder_tree':
                    for tag in (self.DIR,self.DIRLINK,self.UPDIR):
                        tree.tag_configure(
                            tag,
                            foreground=self.folder_color,
                            font='TkDefaultFont 10 bold',
                        )
            except TclError:
                pass

        self.current_theme_label=theme_label

    def translate_existing_ui(self,old_language,new_language):
        def build_translations(source_language):
            translations={}
            ambiguous=set()
            for source_text in langs.STR_DICT:
                old_text=langs.STR(source_text,source_language)
                new_text=langs.STR(source_text,new_language)
                if not old_text or old_text==new_text or old_text in ambiguous:
                    continue
                previous=translations.get(old_text)
                if previous is not None and previous!=new_text:
                    translations.pop(old_text,None)
                    ambiguous.add(old_text)
                else:
                    translations[old_text]=new_text
            return translations

        translations=build_translations(old_language)
        english_translations=build_translations('English')
        ordered_translations=sorted(
            translations.items(),
            key=lambda item:len(item[0]),
            reverse=True,
        )

        def translate_text(value):
            if not isinstance(value,str) or not value:
                return value
            if value in translations:
                return translations[value]
            if value in english_translations:
                return english_translations[value]
            for old_text,new_text in ordered_translations:
                pattern=r'(?<!\w)'+re.escape(old_text)+r'(?!\w)'
                value=re.sub(pattern,lambda _match:new_text,value)
            return value

        visited_widgets=set()
        visited_menus=set()

        def update_menu(menu):
            menu_id=str(menu)
            if menu_id in visited_menus:
                return
            visited_menus.add(menu_id)
            try:
                last_index=menu.index('end')
            except TclError:
                return
            if last_index is None:
                return
            for index in range(last_index+1):
                try:
                    item_type=menu.type(index)
                    if item_type in ('command','checkbutton','radiobutton','cascade'):
                        old_label=menu.entrycget(index,'label')
                        new_label=translate_text(old_label)
                        if new_label!=old_label:
                            menu.entryconfigure(index,label=new_label)
                    if item_type=='cascade':
                        menu_path=menu.entrycget(index,'menu')
                        if menu_path:
                            update_menu(menu.nametowidget(menu_path))
                except (TclError,KeyError):
                    continue

        def update_widget(widget):
            widget_id=str(widget)
            if widget_id in visited_widgets:
                return
            visited_widgets.add(widget_id)

            try:
                old_text=widget.cget('text')
                new_text=translate_text(old_text)
                if new_text!=old_text:
                    widget.configure(text=new_text)
            except TclError:
                pass

            try:
                widget_class=widget.winfo_class()
                if widget_class in {
                    'Label','TLabel','Button','TButton','Checkbutton',
                    'TCheckbutton','Radiobutton','TRadiobutton',
                    'Menubutton','TMenubutton','Message',
                }:
                    text_variable=widget.cget('textvariable')
                    if text_variable:
                        old_text=widget.getvar(text_variable)
                        new_text=translate_text(old_text)
                        if new_text!=old_text:
                            widget.setvar(text_variable,new_text)
            except TclError:
                pass

            try:
                if widget.winfo_class()=='Toplevel':
                    old_title=widget.title()
                    new_title=translate_text(old_title)
                    if new_title!=old_title:
                        widget.title(new_title)
            except TclError:
                pass

            try:
                if widget.winfo_class()=='TNotebook':
                    for tab in widget.tabs():
                        old_text=widget.tab(tab,'text')
                        new_text=translate_text(old_text)
                        if new_text!=old_text:
                            widget.tab(tab,text=new_text)
            except TclError:
                pass

            if isinstance(widget,Treeview):
                try:
                    columns=('#0',)+tuple(widget['columns'])
                    for column in columns:
                        old_heading=widget.heading(column,'text')
                        if column in getattr(self,'org_label',{}):
                            sort_indicator=''
                            for indicator in (' \u25BC',' \u25B2'):
                                if old_heading.endswith(indicator):
                                    sort_indicator=indicator
                                    break
                            new_label=translate_text(self.org_label[column])
                            self.org_label[column]=new_label
                            new_heading=new_label+sort_indicator
                        else:
                            new_heading=translate_text(old_heading)
                        if new_heading!=old_heading:
                            widget.heading(column,text=new_heading)
                except TclError:
                    pass

            try:
                menu_path=widget.cget('menu')
                if menu_path:
                    update_menu(widget.nametowidget(menu_path))
            except (TclError,KeyError):
                pass

            try:
                children=widget.winfo_children()
            except TclError:
                return
            for child in children:
                update_widget(child)

        update_widget(self.main)
        for dialog in tuple(self.__dict__.values()):
            dialog_widget=getattr(dialog,'widget',None)
            if dialog_widget is not None:
                update_widget(dialog_widget)
            dialog_message=getattr(dialog,'message',None)
            if isinstance(dialog_message,str):
                dialog.message=translate_text(dialog_message)
            for attribute in (
                'copy_message_title',
                'copy_message_text',
                'empty_name_message',
            ):
                attribute_value=getattr(dialog,attribute,None)
                if isinstance(attribute_value,str):
                    setattr(dialog,attribute,translate_text(attribute_value))

        for value in tuple(self.__dict__.values()):
            if isinstance(value,Menu):
                update_menu(value)

        for key,message in tuple(self.tooltip_message.items()):
            self.tooltip_message[key]=translate_text(message)
        translated_tooltip_types={}
        for (widget,message),is_info in tuple(self.type_info_or_help.items()):
            translated_message=translate_text(message)
            translated_tooltip_types[widget,translated_message]=is_info
        self.type_info_or_help=translated_tooltip_types

    def pre_show_settings(self,on_main_window_dialog=True,new_widget=None):
        original_language=self.cfg_get(CFG_LANG)
        if original_language not in langs.lang_dict:
            original_language='English'
        self.settings_language_original=original_language
        self.settings_theme_original=self.current_theme_label
        _ = {var.set(self.cfg_get_bool(key)) for var,key in self.settings}
        _ = {var.set(self.cfg_get(key)) for var,key in self.settings_str}
        self.settings_columns_preview()
        self.lang_var.set(original_language)
        self.theme_var.set(self.current_theme_label)
        return self.pre_show(on_main_window_dialog=on_main_window_dialog,new_widget=new_widget)

    def widget_tooltip(self,widget,message,type_info_or_help=True):
        self.type_info_or_help[widget,message] = type_info_or_help
        widget.bind("<Motion>", lambda event : self.motion_on_widget(event,message))
        widget.bind("<Leave>", lambda event : self.widget_leave())

    def fix_text_dialog(self,dialog):
        dialog.find_lab.configure(image=self.ico_search_text,text=STR(' Search:'),compound='left',bg=self.bg_color)
        dialog.find_prev_butt.configure(image=self.ico_left)
        dialog.find_next_butt.configure(image=self.ico_right)

        dialog.text.configure(bg=self.bg_content,fg=self.fg_content)
        dialog.text.configure(bg=self.bg_content,fg=self.fg_content)

        self.widget_tooltip(dialog.find_prev_butt,STR('Find prev') + ' (Shift+F3)')
        self.widget_tooltip(dialog.find_next_butt,STR('Find next') + ' (F3)')
        self.widget_tooltip(dialog.find_cs,STR('Case Sensitive'))
        self.widget_tooltip(dialog.find_info_lab,STR('index of the selected search result / search results total'))

        dialog.find_var.set( self.cfg_get(CFG_KEY_SEARCH_TXT_STRING) )
        dialog.find_cs_var.set( self.cfg_get_bool(CFG_KEY_SEARCH_TXT_CS) )

    def store_text_dialog_fields(self,dialog):
        self.cfg.set(CFG_KEY_SEARCH_TXT_STRING,dialog.find_var.get())
        self.cfg.set_bool(CFG_KEY_SEARCH_TXT_CS,dialog.find_cs_var.get())

    @restore_status_line
    @block
    def get_settings_dialog(self):
        if not self.settings_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.settings_dialog=GenericDialog(
                self.main,
                self.main_icon_tuple,
                self.bg_color,
                STR('Settings'),
                pre_show=self.pre_show_settings,
                post_close=self.post_close,
                min_height=760,
            )
            self.settings_dialog.command_on_close=self.settings_cancel

            self.theme = StringVar()
            self.show_full_hash = BooleanVar()
            self.show_tooltips_info = BooleanVar()
            self.show_tooltips_help = BooleanVar()
            self.preview_auto_update = BooleanVar()
            self.auto_mark = BooleanVar()
            self.forget_dialog = BooleanVar()

            self.show_full_paths = BooleanVar()
            self.show_mode = StringVar()
            self.show_size_column_var = BooleanVar()
            self.show_copies_column_var = BooleanVar()
            self.show_change_time_column_var = BooleanVar()

            self.create_relative_symlinks = BooleanVar()
            self.erase_empty_directories = BooleanVar()
            self.abort_on_error = BooleanVar()
            self.send_to_trash = BooleanVar()

            self.allow_delete_all = BooleanVar()
            self.skip_incorrect_groups = BooleanVar()
            self.allow_delete_non_duplicates = BooleanVar()

            self.confirm_show_hash_and_size = BooleanVar()

            self.confirm_show_links_targets = BooleanVar()
            self.file_open_wrapper = StringVar()
            self.folders_open_wrapper = StringVar()
            self.folders_open_wrapper_params = StringVar()

            self.settings = [
                (self.show_full_hash,CFG_KEY_SHOW_FULL_FILE_HASH),
                (self.show_tooltips_info,CFG_KEY_SHOW_TOOLTIPS_INFO),
                (self.show_tooltips_help,CFG_KEY_SHOW_TOOLTIPS_HELP),
                (self.preview_auto_update,CFG_KEY_PREVIEW_AUTO_UPDATE),
                (self.auto_mark,CFG_KEY_AUTO_MARK),
                (self.forget_dialog,CFG_KEY_FORGET_DIALOG),
                (self.show_full_paths,CFG_KEY_FULL_PATHS),
                (self.show_size_column_var,CFG_KEY_SHOW_SIZE_COLUMN),
                (self.show_copies_column_var,CFG_KEY_SHOW_COPIES_COLUMN),
                (self.show_change_time_column_var,CFG_KEY_SHOW_CHANGE_TIME_COLUMN),
                (self.create_relative_symlinks,CFG_KEY_REL_SYMLINKS),
                (self.erase_empty_directories,CFG_ERASE_EMPTY_DIRS),
                (self.abort_on_error,CFG_ABORT_ON_ERROR),
                (self.send_to_trash,CFG_SEND_TO_TRASH),
                (self.confirm_show_hash_and_size,CFG_CONFIRM_SHOW_FILE_HASH_SIZE),
                (self.confirm_show_links_targets,CFG_CONFIRM_SHOW_LINKSTARGETS),
                (self.allow_delete_all,CFG_ALLOW_DELETE_ALL),
                (self.skip_incorrect_groups,CFG_SKIP_INCORRECT_GROUPS),
                (self.allow_delete_non_duplicates,CFG_ALLOW_DELETE_NON_DUPLICATES)
            ]
            self.settings_str = [
                (self.theme,CFG_THEME),
                (self.show_mode,CFG_KEY_SHOW_MODE),
                (self.file_open_wrapper,CFG_KEY_WRAPPER_FILE),
                (self.folders_open_wrapper,CFG_KEY_WRAPPER_FOLDERS),
                (self.folders_open_wrapper_params,CFG_KEY_WRAPPER_FOLDERS_PARAMS)
            ]

            row = 0

            lang_frame = Frame(self.settings_dialog.area_main)
            lang_frame.grid(row=row, column=0, sticky='news',padx=4,pady=4) ; row+=1

            Label(lang_frame,text=STR('Language:'),anchor='w').grid(row=0, column=0, sticky='wens',padx=8,pady=4)
            self.lang_var = StringVar()
            self.lang_cb = Combobox(lang_frame,values=list(langs.lang_dict.keys()),textvariable=self.lang_var,state='readonly',width=16)
            self.lang_cb.grid(row=0, column=1, sticky='news',padx=4,pady=4)
            self.lang_cb.bind('<<ComboboxSelected>>',self.settings_language_preview)

            Label(lang_frame,text=STR('Theme') + ':',anchor='w').grid(row=0, column=3, sticky='wens',padx=8,pady=4)
            self.theme_var = StringVar()

            self.theme_cb = Combobox(lang_frame,values=list(self.themes_combos.keys()),textvariable=self.theme_var,state='readonly',width=16)
            self.theme_cb.grid(row=0, column=4, sticky='news',padx=4,pady=4)
            self.theme_cb.bind('<<ComboboxSelected>>',self.settings_theme_preview)

            lang_frame.grid_columnconfigure( 2, weight=1)

            label_frame=LabelFrame(self.settings_dialog.area_main, text=STR("Results display mode"),borderwidth=2,bg=self.bg_color)
            label_frame.grid(row=row,column=0,sticky='wens',padx=3,pady=3) ; row+=1

            self_widget_tooltip = self.widget_tooltip
            (cb_30:=Radiobutton(label_frame, text = ' ' + STR('All (default)'), variable=self.show_mode,value='0')).grid(row=0,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_30,STR('Show all results'))

            (cb_3:=Radiobutton(label_frame, text = ' ' + STR('Cross paths'), variable=self.show_mode,value='1')).grid(row=0,column=1,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_3,STR('TOOLTIP_CP'))

            (cb_3a:=Radiobutton(label_frame, text = ' ' + STR('Same directory'), variable=self.show_mode,value='2')).grid(row=0,column=2,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_3a,STR('TOOLTIP_SD'))

            label_frame.grid_columnconfigure((0,1,2), weight=1)

            label_frame=LabelFrame(self.settings_dialog.area_main, text=STR("Main panels and dialogs"),borderwidth=2,bg=self.bg_color)
            label_frame.grid(row=row,column=0,sticky='wens',padx=3,pady=3) ; row+=1

            (cb_1:=Checkbutton(label_frame, text = ' ' + STR('Show full file hash'), variable=self.show_full_hash)).grid(row=0,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_1,STR('TOOLTIP_SFC'))

            (cb_2:=Checkbutton(label_frame, text = ' ' + STR('Show full scan paths'), variable=self.show_full_paths)).grid(row=1,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_2,STR('TOOLTIP_SFSP'))

            Checkbutton(label_frame, text = ' ' + STR('Show info tooltips'), variable=self.show_tooltips_info).grid(row=2,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(label_frame, text = ' ' + STR('Show help tooltips'), variable=self.show_tooltips_help).grid(row=3,column=0,sticky='wens',padx=3,pady=2)

            (preview_auto_update_cb:=Checkbutton(label_frame, text = ' ' + STR('Preview auto update'), variable=self.preview_auto_update)).grid(row=4,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(preview_auto_update_cb,STR('TOOLTIP_PAU'))

            (auto_mark_cb:=Checkbutton(label_frame, text = ' ' + STR('Auto-mark behavior'), variable=self.auto_mark)).grid(row=5,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(auto_mark_cb,STR('TOOLTIP_AMB'))

            (confirm_forget_cb:=Checkbutton(label_frame, text = ' ' + STR('Show group hiding confirmation dialog'), variable=self.forget_dialog)).grid(row=6,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(confirm_forget_cb,STR('TOOLTIP_GF'))

            Checkbutton(
                label_frame,
                text=' ' + STR('Show Size column'),
                variable=self.show_size_column_var,
                command=self.settings_columns_preview,
            ).grid(row=7,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(
                label_frame,
                text=' ' + STR('Show Copies column'),
                variable=self.show_copies_column_var,
                command=self.settings_columns_preview,
            ).grid(row=8,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(
                label_frame,
                text=' ' + STR('Show Change Time column'),
                variable=self.show_change_time_column_var,
                command=self.settings_columns_preview,
            ).grid(row=9,column=0,sticky='wens',padx=3,pady=2)

            label_frame=LabelFrame(self.settings_dialog.area_main, text=STR("Confirmation dialogs"),borderwidth=2,bg=self.bg_color)
            label_frame.grid(row=row,column=0,sticky='wens',padx=3,pady=3) ; row+=1

            (cb_3:=Checkbutton(label_frame, text = ' ' + STR('Skip groups with invalid selection'), variable=self.skip_incorrect_groups)).grid(row=0,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_3,STR('TOOLTIP_SGWIS'))

            (cb_4:=Checkbutton(label_frame, text = ' ' + STR('Allow deletion of all copies'), variable=self.allow_delete_all,image=self.ico_warning,compound='right')).grid(row=1,column=0,sticky='wens',padx=3,pady=2)
            self_widget_tooltip(cb_4,STR('TOOLTIP_ADOAC') )

            Checkbutton(label_frame, text = ' ' + STR('Show soft links targets'), variable=self.confirm_show_links_targets ).grid(row=2,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(label_frame, text = ' ' + STR('Show file hash/GROUP and size'), variable=self.confirm_show_hash_and_size ).grid(row=3,column=0,sticky='wens',padx=3,pady=2)

            label_frame=LabelFrame(self.settings_dialog.area_main, text=STR("Processing"),borderwidth=2,bg=self.bg_color)
            label_frame.grid(row=row,column=0,sticky='wens',padx=3,pady=3) ; row+=1

            Checkbutton(label_frame, text = ' ' + STR('Create relative symbolic links'), variable=self.create_relative_symlinks).grid(row=0,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(label_frame, text = ' ' + STR('Send Files to') + ' ' + (STR('Recycle Bin') if windows else STR('Trash')) + ' ' + STR('instead of deleting them'), variable=self.send_to_trash ).grid(row=1,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(label_frame, text = ' ' + STR('Erase remaining empty directories'), variable=self.erase_empty_directories).grid(row=2,column=0,sticky='wens',padx=3,pady=2)
            Checkbutton(label_frame, text = ' ' + STR('Abort on first error'), variable=self.abort_on_error).grid(row=3,column=0,sticky='wens',padx=3,pady=2)

            #Checkbutton(fr, text = 'Allow to delete regular files (WARNING!)', variable=self.allow_delete_non_duplicates        ).grid(row=row,column=0,sticky='wens',padx=3,pady=2)

            label_frame=LabelFrame(self.settings_dialog.area_main, text=STR("Opening wrappers"),borderwidth=2,bg=self.bg_color)
            label_frame.grid(row=row,column=0,sticky='wens',padx=3,pady=3) ; row+=1

            Label(label_frame,text=STR('parameters #'),bg=self.bg_color,anchor='n').grid(row=0, column=2,sticky='news')

            Label(label_frame,text=STR('File') + ': ',bg=self.bg_color,anchor='w').grid(row=1, column=0,sticky='news')
            (en_1:=Entry(label_frame,textvariable=self.file_open_wrapper)).grid(row=1, column=1,sticky='news',padx=3,pady=2)
            self_widget_tooltip(en_1,STR('TOOLTIP_OW') )

            Label(label_frame,text=STR('Folders: '),bg=self.bg_color,anchor='w').grid(row=2, column=0,sticky='news')
            (en_2:=Entry(label_frame,textvariable=self.folders_open_wrapper)).grid(row=2, column=1,sticky='news',padx=3,pady=2)
            self_widget_tooltip(en_2,STR('TOOLTIP_FOLDERS'))

            (cb_2:=Combobox(label_frame,values=('1','2','3','4','5','6','7','8','all'),textvariable=self.folders_open_wrapper_params,state='readonly') ).grid(row=2, column=2,sticky='ew',padx=3)
            self_widget_tooltip(cb_2,STR('TOOLTIP_FOLDERS_NUMBER'))

            label_frame.grid_columnconfigure(1, weight=1)

            bfr=Frame(self.settings_dialog.area_main,bg=self.bg_color)

            bfr.grid(row=row,column=0) ; row+=1

            Button(bfr, text=STR('Set defaults'),width=14, command=self.settings_reset).pack(side='left', anchor='n',padx=5,pady=5)
            Button(bfr, text=STR('OK'), width=14, command=self.settings_ok ).pack(side='left', anchor='n',padx=5,pady=5,fill='both')
            self.cancel_button=Button(bfr, text=STR('Cancel'), width=14 ,command=self.settings_cancel )
            self.cancel_button.pack(side='right', anchor='n',padx=5,pady=5)

            self.settings_dialog.area_main.grid_columnconfigure(0, weight=1)

            self.settings_dialog.area_main.grid_rowconfigure(row, weight=1); row+=1

            self.settings_dialog_created = True

        self.lang_var.set(self.cfg_get(CFG_LANG))
        self.theme_var.set(self.cfg_get(CFG_THEME))

        return self.settings_dialog

    @restore_status_line
    @block
    def get_info_dialog_on_main(self):
        if not self.info_dialog_on_main_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_main = LabelDialog(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)

            self.info_dialog_on_main_created = True

        return self.info_dialog_on_main

    @restore_status_line
    @block
    def get_info_dialog_on_settings(self):
        if not self.info_dialog_on_settings_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_settings = LabelDialog(self.settings_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)

            self.info_dialog_on_settings_created = True

        return self.info_dialog_on_settings

    @restore_status_line
    @block
    def get_text_ask_dialog(self):
        if not self.text_ask_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.text_ask_dialog = TextDialogQuestion(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close,image=self.ico_warning)
            self.fix_text_dialog(self.text_ask_dialog)

            self.text_ask_dialog_created = True

        return self.text_ask_dialog

    @restore_status_line
    @block
    def get_simple_question_dialog(self):
        if not self.simple_question_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.simple_question_dialog = LabelDialogQuestion(self.main,(self.ico_warning,self.ico_warning),self.bg_color,pre_show=self.pre_show,post_close=self.post_close,image=self.ico_warning)

            self.simple_question_dialog.cancel_button.configure(text=STR('Cancel'),compound='left')
            try:
                self.simple_question_dialog.label.configure(font=('Courier', 10))
            except:
                try:
                    self.simple_question_dialog.label.configure(font=('TkFixedFont', 10))
                except:
                    pass

            self.simple_question_dialog_created = True

        return self.simple_question_dialog

    @restore_status_line
    @block
    def get_text_info_dialog(self):
        if not self.text_info_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.text_info_dialog = TextDialogInfo(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.fix_text_dialog(self.text_info_dialog)

            self.text_info_dialog_created = True

        return self.text_info_dialog

    @restore_status_line
    @block
    def get_info_dialog_on_scan(self):
        if not self.info_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_scan = LabelDialog(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))

            self.info_dialog_on_scan_created = True

        return self.info_dialog_on_scan

    @restore_status_line
    @block
    def get_exclude_dialog_on_scan(self):
        if not self.exclude_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.exclude_dialog_on_scan = EntryDialogQuestion(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))
            self.exclude_dialog_on_scan_created = True

        return self.exclude_dialog_on_scan

    @restore_status_line
    @block
    def get_progress_dialog_on_scan(self):
        if not self.progress_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.progress_dialog_on_scan = ProgressDialog(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))
            self.progress_dialog_on_scan.command_on_close = self.progress_dialog_abort

            self.progress_dialog_on_scan.abort_button.bind("<Leave>", lambda event : self.widget_leave())
            self.progress_dialog_on_scan.abort_button.bind("<Motion>", lambda event : self.motion_on_widget(event) )

            self.progress_dialog_on_scan_created = True

        return self.progress_dialog_on_scan

    @restore_status_line
    @block
    def get_progress_dialog_on_main(self):
        if not self.progress_dialog_on_main_created:
            self.status(STR("Creating dialog ..."))

            self.progress_dialog_on_main = ProgressDialog(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.progress_dialog_on_main.command_on_close = self.progress_dialog_abort

            self.progress_dialog_on_main.abort_button.pack_forget()

            #self.progress_dialog_on_main.abort_button.bind("<Leave>", lambda event : self.widget_leave())
            #self.progress_dialog_on_main.abort_button.bind("<Motion>", lambda event : self.motion_on_widget(event,'processing...') )

            self.progress_dialog_on_main_created = True

        return self.progress_dialog_on_main

    @restore_status_line
    @block
    def get_mark_dialog_on_groups(self):
        if not self.mark_dialog_on_groups_created:
            self.status(STR("Creating dialog ..."))

            self.mark_dialog_on_groups = CheckboxEntryDialogQuestion(self.groups_tree,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.mark_dialog_on_groups_created = True
            self.get_info_dialog_on_mark_groups()

        return self.mark_dialog_on_groups

    @restore_status_line
    @block
    def get_mark_dialog_on_folder(self):
        if not self.mark_dialog_on_folder_created:
            self.status(STR("Creating dialog ..."))

            self.mark_dialog_on_folder = CheckboxEntryDialogQuestion(self.folder_tree,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.mark_dialog_on_folder_created = True
            self.get_info_dialog_on_mark_folder()

        return self.mark_dialog_on_folder

    @restore_status_line
    @block
    def get_info_dialog_on_mark_groups(self):
        if not self.info_dialog_on_mark_groups_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_mark[self.groups_tree] = LabelDialog(self.mark_dialog_on_groups.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))
            self.info_dialog_on_mark_groups_created = True

        return self.info_dialog_on_mark[self.groups_tree]

    @restore_status_line
    @block
    def get_info_dialog_on_mark_folder(self):
        if not self.info_dialog_on_mark_folder_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_mark[self.folder_tree] = LabelDialog(self.mark_dialog_on_folder.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))
            self.info_dialog_on_mark_folder_created = True

        return self.info_dialog_on_mark[self.folder_tree]

    @restore_status_line
    @block
    def get_find_dialog_on_groups(self):
        if not self.find_dialog_on_groups_created:
            self.status(STR("Creating dialog ..."))

            self.find_dialog_on_groups = FindEntryDialog(self.groups_tree,self.main_icon_tuple,self.bg_color,self.find_mod,self.find_prev_from_dialog,self.find_next_from_dialog,pre_show=self.pre_show,post_close=self.post_close)
            self.info_dialog_on_find[self.groups_tree] = LabelDialog(self.find_dialog_on_groups.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))

            self.find_dialog_on_groups.button_prev.configure(text=STR('prev') + " (SHIFT+F3)")
            self.find_dialog_on_groups.button_next.configure(text=STR('next') + " (F3)")
            self.find_dialog_on_groups.cancel_button.configure(text=STR('Cancel'))

            self.find_dialog_on_groups_created = True
        return self.find_dialog_on_groups

    @restore_status_line
    @block
    def get_find_dialog_on_folder(self):
        if not self.find_dialog_on_folder_created:
            self.status(STR("Creating dialog ..."))

            self.find_dialog_on_folder = FindEntryDialog(self.folder_tree,self.main_icon_tuple,self.bg_color,self.find_mod,self.find_prev_from_dialog,self.find_next_from_dialog,pre_show=self.pre_show,post_close=self.post_close)
            self.info_dialog_on_find[self.folder_tree] = LabelDialog(self.find_dialog_on_folder.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(False))

            self.find_dialog_on_folder.button_prev.configure(text=STR('prev') + " (SHIFT+F3)")
            self.find_dialog_on_folder.button_next.configure(text=STR('next') + " (F3)")
            self.find_dialog_on_folder.cancel_button.configure(text=STR('Cancel'))

            self.find_dialog_on_folder_created = True

        return self.find_dialog_on_folder

    def _about_animation_colors(self):
        if self.fg_content == 'white':
            return ('#F2C14E', '#73C8A9', '#77A6F7', '#D98BC3', '#F08A5D')
        return ('#A56800', '#34785C', '#386CB0', '#A64D7A', '#B84F24')

    def _stop_about_animation(self):
        job = getattr(self, 'about_animation_job', None)
        if job is not None:
            dialog = getattr(self, 'about_dialog', None)
            if dialog is not None:
                try:
                    dialog.widget.after_cancel(job)
                except TclError:
                    pass
            self.about_animation_job = None

    def _start_about_animation(self):
        self._stop_about_animation()
        self.about_animation_step = 0
        self.about_animation_from = (184, 115, 51)
        self.about_animation_to = random.choice(self._about_animation_colors())

        def animate():
            dialog = self.about_dialog.widget
            try:
                if not dialog.winfo_exists():
                    self.about_animation_job = None
                    return
            except TclError:
                self.about_animation_job = None
                return

            steps_per_transition = 40
            step = self.about_animation_step
            if step >= steps_per_transition:
                previous = self.about_animation_to.lstrip('#')
                self.about_animation_from = tuple(
                    int(previous[index:index + 2], 16) for index in (0, 2, 4)
                )
                self.about_animation_to = random.choice(self._about_animation_colors())
                self.about_animation_step = step = 0

            progress = step / steps_per_transition
            eased_progress = progress * progress * (3 - 2 * progress)
            target = self.about_animation_to.lstrip('#')
            target_rgb = tuple(int(target[index:index + 2], 16) for index in (0, 2, 4))
            color = '#{:02x}{:02x}{:02x}'.format(*(
                round(start + (end - start) * eased_progress)
                for start, end in zip(self.about_animation_from, target_rgb)
            ))
            try:
                for tag in self.about_star_tags:
                    self.about_star_label.tag_configure(tag, foreground=color)
                self.about_animation_step += 1
                self.about_animation_job = dialog.after(40, animate)
            except TclError:
                self.about_animation_job = None

        animate()

    @restore_status_line
    @block
    def get_about_dialog(self):
        if not self.about_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.about_dialog = GenericDialog(
                self.main,
                self.main_icon_tuple,
                self.bg_color,
                '',
                pre_show=self.pre_show,
                post_close=self.post_close,
                min_width=640,
                min_height=560,
            )

            original_pre_show = self.about_dialog.pre_show
            original_post_close = self.about_dialog.post_close

            def about_pre_show(new_widget):
                if original_pre_show:
                    original_pre_show(new_widget=new_widget)
                self._start_about_animation()

            def about_post_close():
                self._stop_about_animation()
                if original_post_close:
                    original_post_close()

            self.about_dialog.pre_show = about_pre_show
            self.about_dialog.post_close = about_post_close

            frame = LabelFrame(self.about_dialog.area_main,text='',bd=2,bg=self.bg_color,takefocus=False)
            frame.grid(row=0,column=0,sticky='news',padx=4,pady=4)
            self.about_dialog.area_main.grid_rowconfigure(0, weight=1)

            star_request1 = 'If you find my projects useful'
            star_request2 = 'I would be grateful if you could leave a star'
            app_title_line = f'DUDE (DUplicates DEtector) {VER_TIMESTAMP}'
            project_link_label = HOMEPAGE.removeprefix('https://')
            text = (
                f'{app_title_line}\n{project_link_label}\n\n'
                'Piotr Jochymek\nemail\n\n'
                f'{star_request1}\n{star_request2}\n\n'
            )
            component_versions_text = distro_info.strip('\n')
            lab2_text = (
                component_versions_text
                + '\n\nSettings directory\nCache directory\nLogs directory\n\nCurrent log file\n'
            )
            about_text = (text + lab2_text).strip('\n')

            default_font = tk_font.nametofont('TkDefaultFont', root=self.main)
            self.about_bold_font = default_font.copy()
            self.about_bold_font.configure(weight='bold')
            default_font_size = int(default_font.actual('size'))
            smaller_font_size = (
                max(1, default_font_size - 2) if default_font_size > 0
                else default_font_size + 2 if default_font_size < 0
                else -1
            )
            self.about_component_font = default_font.copy()
            self.about_component_font.configure(size=smaller_font_size)

            about_label = Text(
                frame,
                wrap='word',
                height=about_text.count('\n') + 1,
                bg=self.bg_color,
                bd=0,
                relief='flat',
                cursor='arrow',
                font='TkDefaultFont',
            )
            about_label.pack(expand=1,fill='both')
            about_label.insert('1.0',about_text)
            about_label.tag_add('centered','1.0','end')
            about_label.tag_configure('centered',justify='center')

            app_title_start = about_label.search(app_title_line,'1.0','end')
            if app_title_start:
                app_title_end = about_label.index(f'{app_title_start}+{len(app_title_line)} chars')
                about_label.tag_add('app_title',app_title_start,app_title_end)
                about_label.tag_configure('app_title',font=self.about_bold_font)

            if component_versions_text:
                component_start = about_label.index(f'1.0 + {len(text)} chars')
                component_end = about_label.index(
                    f'{component_start}+{len(component_versions_text)} chars'
                )
                about_label.tag_add('component_versions',component_start,component_end)
                about_label.tag_configure(
                    'component_versions',
                    font=self.about_component_font,
                )

            for star_line in (star_request1,star_request2):
                star_start = about_label.search(star_line,'1.0','end')
                if star_start:
                    star_end = about_label.index(f'{star_start}+{len(star_line)} chars')
                    about_label.tag_add(star_line,star_start,star_end)
                    about_label.tag_configure(
                        star_line,
                        foreground='#B87332',
                        font=self.about_bold_font,
                    )

            self.about_star_label = about_label
            self.about_star_tags = (star_request1, star_request2)

            links = (
                ('author','Piotr Jochymek','https://github.com/PJDude'),
                ('email','email','mailto:PJ.soft.dev.x@gmail.com'),
                ('project',project_link_label,HOMEPAGE),
                ('settings_dir','Settings directory',CONFIG_DIR),
                ('cache_dir','Cache directory',CACHE_DIR),
                ('logs_dir','Logs directory',LOG_DIR),
                ('current_log','Current log file',log),
            )
            for tag,label,target in links:
                start = about_label.search(label,'1.0','end')
                if start:
                    end = about_label.index(f'{start}+{len(label)} chars')
                    about_label.tag_add(tag,start,end)
                    about_label.tag_configure(tag,foreground='#0645ad',underline=True)
                    about_label.tag_bind(tag,'<Button-1>',lambda event,url=target:self.system_wrapper(url))
                    about_label.tag_bind(tag,'<Enter>',lambda event:about_label.configure(cursor='hand2'))
                    about_label.tag_bind(tag,'<Leave>',lambda event:about_label.configure(cursor='arrow'))

            about_label.configure(state='disabled')
            self.about_dialog_created = True

        return self.about_dialog

    @restore_status_line
    @block
    def get_license_dialog(self):
        if not self.license_dialog_created:
            self.status(STR("Creating dialog ..."))

            try:
                self.license=Path(path_join(DUDE_DIR,'LICENSE')).read_text(encoding='ASCII')
            except Exception as exception_lic:
                l_error(exception_lic)
                try:
                    self.license=Path(path_join(dirname(DUDE_DIR),'LICENSE')).read_text(encoding='ASCII')
                except Exception as exception_2:
                    l_error(exception_2)
                    self.exit()

            self.license_dialog = GenericDialog(self.main,(self.ico['license'],self.ico['license']),self.bg_color,'',pre_show=self.pre_show,post_close=self.post_close,min_width=800,min_height=520)

            frame1 = LabelFrame(self.license_dialog.area_main,text='',bd=2,bg=self.bg_color,takefocus=False)
            frame1.grid(row=0,column=0,sticky='news',padx=4,pady=4)
            self.license_dialog.area_main.grid_rowconfigure(0, weight=1)

            lab_courier=Label(frame1,text=self.license,bg=self.bg_color,justify='center')
            lab_courier.pack(expand=1,fill='both')

            try:
                lab_courier.configure(font=('Courier', 10))
            except:
                try:
                    lab_courier.configure(font=('TkFixedFont', 10))
                except:
                    pass

            self.license_dialog_created = True

        return self.license_dialog

    def settings_language_preview(self,event=None):
        selected_language=self.lang_var.get()
        if selected_language not in langs.lang_dict:
            return
        current_language=langs.lang_id
        if selected_language==current_language:
            return
        langs.set(selected_language)
        self.translate_existing_ui(current_language,selected_language)

    def settings_columns_preview(self):
        self.apply_result_column_visibility(
            self.show_size_column_var.get(),
            self.show_copies_column_var.get(),
            self.show_change_time_column_var.get(),
        )

    def settings_theme_preview(self,event=None):
        selected_theme=self.theme_var.get()
        if selected_theme not in self.themes_combos:
            return
        if selected_theme==self.current_theme_label:
            return

        current_theme=self.current_theme_label
        try:
            self.apply_theme(selected_theme)
        except Exception as error:
            try:
                self.apply_theme(current_theme)
            except Exception as rollback_error:
                raise RuntimeError('Could not restore the previous theme') from rollback_error
            self.theme_var.set(current_theme)
            self.get_info_dialog_on_settings().show(
                STR('Theme preview failed'),
                str(error),
            )

    def settings_cancel(self):
        original_language=getattr(
            self,
            'settings_language_original',
            self.cfg_get(CFG_LANG),
        )
        if original_language in langs.lang_dict and original_language!=langs.lang_id:
            active_language=langs.lang_id
            langs.set(original_language)
            self.translate_existing_ui(active_language,original_language)
        self.lang_var.set(original_language)

        original_theme=getattr(
            self,
            'settings_theme_original',
            self.cfg_get(CFG_THEME),
        )
        if (
            original_theme in self.themes_combos
            and original_theme!=self.current_theme_label
        ):
            self.apply_theme(original_theme)
        self.theme_var.set(original_theme)
        self.show_size_column_var.set(
            self.cfg_get_bool(CFG_KEY_SHOW_SIZE_COLUMN)
        )
        self.show_copies_column_var.set(
            self.cfg_get_bool(CFG_KEY_SHOW_COPIES_COLUMN)
        )
        self.show_change_time_column_var.set(
            self.cfg_get_bool(CFG_KEY_SHOW_CHANGE_TIME_COLUMN)
        )
        self.apply_result_column_visibility()
        self.settings_dialog.hide(True)

    def settings_ok(self):
        update0=False
        update1=False
        update2=False

        if self.cfg_get(CFG_LANG)!=self.lang_var.get():
            self.cfg.set(CFG_LANG,self.lang_var.get())

        if self.cfg_get(CFG_THEME)!=self.theme_var.get():
            self.cfg.set(CFG_THEME,self.theme_var.get())

        if self.cfg_get_bool(CFG_KEY_SHOW_FULL_FILE_HASH)!=self.show_full_hash.get():
            self.cfg.set_bool(CFG_KEY_SHOW_FULL_FILE_HASH,self.show_full_hash.get())
            update1=True
            update2=True

        if self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_HELP)!=self.show_tooltips_help.get():
            self.cfg.set_bool(CFG_KEY_SHOW_TOOLTIPS_HELP,self.show_tooltips_help.get())

        if self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_INFO)!=self.show_tooltips_info.get():
            self.cfg.set_bool(CFG_KEY_SHOW_TOOLTIPS_INFO,self.show_tooltips_info.get())

        if self.cfg_get_bool(CFG_KEY_PREVIEW_AUTO_UPDATE)!=self.preview_auto_update.get():
            self.cfg.set_bool(CFG_KEY_PREVIEW_AUTO_UPDATE,self.preview_auto_update.get())
            self.preview_auto_update_bool = self.cfg_get_bool(CFG_KEY_PREVIEW_AUTO_UPDATE)

        if self.cfg_get_bool(CFG_KEY_AUTO_MARK)!=self.auto_mark.get():
            self.cfg.set_bool(CFG_KEY_AUTO_MARK,self.auto_mark.get())

        if self.cfg_get_bool(CFG_KEY_FORGET_DIALOG)!=self.forget_dialog.get():
            self.cfg.set_bool(CFG_KEY_FORGET_DIALOG,self.forget_dialog.get())

        if self.cfg_get_bool(CFG_KEY_FULL_PATHS)!=self.show_full_paths.get():
            self.cfg.set_bool(CFG_KEY_FULL_PATHS,self.show_full_paths.get())
            update1=True
            update2=True

        if self.cfg_get_bool(CFG_KEY_SHOW_SIZE_COLUMN)!=self.show_size_column_var.get():
            self.cfg.set_bool(CFG_KEY_SHOW_SIZE_COLUMN,self.show_size_column_var.get())

        if self.cfg_get_bool(CFG_KEY_SHOW_COPIES_COLUMN)!=self.show_copies_column_var.get():
            self.cfg.set_bool(CFG_KEY_SHOW_COPIES_COLUMN,self.show_copies_column_var.get())

        if self.cfg_get_bool(CFG_KEY_SHOW_CHANGE_TIME_COLUMN)!=self.show_change_time_column_var.get():
            self.cfg.set_bool(CFG_KEY_SHOW_CHANGE_TIME_COLUMN,self.show_change_time_column_var.get())

        if self.cfg_get(CFG_KEY_SHOW_MODE)!=self.show_mode.get():
            self.cfg.set(CFG_KEY_SHOW_MODE,self.show_mode.get())
            self.find_params_changed=True
            self.find_result_index=0
            update0=True

        if self.cfg_get_bool(CFG_KEY_REL_SYMLINKS)!=self.create_relative_symlinks.get():
            self.cfg.set_bool(CFG_KEY_REL_SYMLINKS,self.create_relative_symlinks.get())

        if self.cfg_get_bool(CFG_ERASE_EMPTY_DIRS)!=self.erase_empty_directories.get():
            self.cfg.set_bool(CFG_ERASE_EMPTY_DIRS,self.erase_empty_directories.get())

        if self.cfg_get_bool(CFG_ABORT_ON_ERROR)!=self.abort_on_error.get():
            self.cfg.set_bool(CFG_ABORT_ON_ERROR,self.abort_on_error.get())

        if self.cfg_get_bool(CFG_SEND_TO_TRASH)!=self.send_to_trash.get():
            self.cfg.set_bool(CFG_SEND_TO_TRASH,self.send_to_trash.get())

        if self.cfg_get_bool(CFG_ALLOW_DELETE_ALL)!=self.allow_delete_all.get():
            self.cfg.set_bool(CFG_ALLOW_DELETE_ALL,self.allow_delete_all.get())

        if self.cfg_get_bool(CFG_SKIP_INCORRECT_GROUPS)!=self.skip_incorrect_groups.get():
            self.cfg.set_bool(CFG_SKIP_INCORRECT_GROUPS,self.skip_incorrect_groups.get())

        if self.cfg_get_bool(CFG_ALLOW_DELETE_NON_DUPLICATES)!=self.allow_delete_non_duplicates.get():
            self.cfg.set_bool(CFG_ALLOW_DELETE_NON_DUPLICATES,self.allow_delete_non_duplicates.get())

        if self.cfg_get_bool(CFG_CONFIRM_SHOW_FILE_HASH_SIZE)!=self.confirm_show_hash_and_size.get():
            self.cfg.set_bool(CFG_CONFIRM_SHOW_FILE_HASH_SIZE,self.confirm_show_hash_and_size.get())

        if self.cfg_get_bool(CFG_CONFIRM_SHOW_LINKSTARGETS)!=self.confirm_show_links_targets.get():
            self.cfg.set_bool(CFG_CONFIRM_SHOW_LINKSTARGETS,self.confirm_show_links_targets.get())

        if self.cfg_get(CFG_KEY_WRAPPER_FILE)!=self.file_open_wrapper.get():
            self.cfg.set(CFG_KEY_WRAPPER_FILE,self.file_open_wrapper.get())

        if self.cfg_get(CFG_KEY_WRAPPER_FOLDERS)!=self.folders_open_wrapper.get():
            self.cfg.set(CFG_KEY_WRAPPER_FOLDERS,self.folders_open_wrapper.get())

        if self.cfg_get(CFG_KEY_WRAPPER_FOLDERS_PARAMS)!=self.folders_open_wrapper_params.get():
            self.cfg.set(CFG_KEY_WRAPPER_FOLDERS_PARAMS,self.folders_open_wrapper_params.get())

        self.cfg.write()
        self.apply_result_column_visibility()

        self.settings_dialog.hide(True)

        if update0:
            self.groups_show()

        if update1:
            self.groups_tree_update_hash_and_path()

        if update2:
            if self.sel_group_id and self.sel_item and self.sel_path_full:
                self.tree_folder_update()
            else:
                self.tree_folder_update_none()
        self.toolbar_refresh()

    def settings_reset(self):
        _ = {var.set(cfg_defaults[key]) for var,key in self.settings}
        _ = {var.set(cfg_defaults[key]) for var,key in self.settings_str}
        self.settings_columns_preview()
        self.lang_var.set(cfg_defaults[CFG_LANG])
        self.theme_var.set(cfg_defaults[CFG_THEME])
        self.settings_language_preview()
        self.settings_theme_preview()


def bind_app_globals(namespace):
    globals().update(namespace)
