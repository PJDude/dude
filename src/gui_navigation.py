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

from tkinter import TclError

from gui_decorators import block, block_and_log, catched, logwrapper, restore_status_line

class GuiNavigationMixin:
    TOOLTIP_DELAY_MS = 500
    PREVIEW_UPDATE_DELAY_MS = 180

    def semi_selection(self,tree,item):
        #print(f'semi_selection:{tree},{item}')
        if tree==self.main.focus_get():
            tree.focus(item)
        else:
            tree.selection_set(item)

        self.selected[tree]=item

    @catched
    def groups_tree_focus_out(self):
        tree = self.groups_tree
        item=tree.focus()
        if item:
            tree.selection_set(item)
            self.selected[tree]=item

    @catched
    def folder_tree_focus_out(self):
        tree = self.folder_tree
        item = tree.focus()
        if item:
            tree.selection_set(item)
            self.selected[tree]=item

    def groups_tree_focus_in(self):
        try:
            self.sel_tree = tree = self.groups_tree

            if item:=self.selected[tree]:
                tree.focus(item)
                tree.selection_remove(item)
                self.groups_tree_sel_change(item,True)

                self.preview_preload_groups_tree(item)

            tree.configure(style='semi_focus.Treeview')
            self.other_tree[tree].configure(style='no_focus.Treeview')
        except Exception as e:
            l_error(f'groups_tree_focus_in:{e}')

    def folder_tree_focus_in(self):
        try:
            self.sel_tree = tree = self.folder_tree

            if item:=self.selected[tree]:
                tree.focus(item)
                tree.selection_remove(item)
                self.preview_preload_folder_tree(item)

            tree.configure(style='semi_focus.Treeview')
            self.other_tree[tree].configure(style='no_focus.Treeview')
        except Exception as e:
            l_error(f'folder_tree_focus_in:{e}')

    def focusin(self):
        if self.main_locked_by_child:
            self.main_locked_by_child.focus_set()

        self_main = self.main
        self_main.lift()
        #self_main.attributes('-topmost',True)
        #self_main.after_idle(self.main.attributes,'-topmost',False)

        if self.preview_shown:
            self_preview = self.preview

            self_preview.lift()

    def unpost(self):
        self.hide_tooltip()
        self.menubar_unpost()

    def tree_configure(self,tree):
        try:
            self.rows_offset[tree] = (tree.winfo_height() / self.rowhight) // 3
        except :
            self.rows_offset[tree] = 0
        self._fit_result_tree_columns(tree)

    def apply_result_column_visibility(
        self,
        show_size=None,
        show_copies=None,
        show_change_time=None,
    ):
        if show_size is None:
            show_size = self.cfg_get_bool(CFG_KEY_SHOW_SIZE_COLUMN)
        if show_copies is None:
            show_copies = self.cfg_get_bool(CFG_KEY_SHOW_COPIES_COLUMN)
        if show_change_time is None:
            show_change_time = self.cfg_get_bool(CFG_KEY_SHOW_CHANGE_TIME_COLUMN)

        visible_columns = tuple(
            column
            for enabled, column in (
                (show_size, 'size_h'),
                (show_copies, 'instances_h'),
                (show_change_time, 'ctime_h'),
            )
            if enabled
        )
        self.groups_tree['displaycolumns'] = ('path', 'file') + visible_columns
        self.folder_tree['displaycolumns'] = ('file',) + visible_columns
        for tree in (self.groups_tree, self.folder_tree):
            self.main.after_idle(self._fit_result_tree_columns, tree)

    def _fit_result_tree_columns(self,tree):
        if tree.winfo_width() <= 1:
            return

        display_columns = tuple(tree['displaycolumns'])
        flexible_column = 'path' if tree is self.groups_tree else 'file'
        if flexible_column not in display_columns:
            return

        other_columns_width = sum(
            int(tree.column(column, 'width'))
            for column in display_columns
            if column != flexible_column
        )
        available_width = (
            int(tree.winfo_width())
            - int(tree.column('#0', 'width'))
            - 4
        )
        target_width = max(
            int(tree.column(flexible_column, 'minwidth')),
            available_width - other_columns_width,
        )
        if int(tree.column(flexible_column, 'width')) != target_width:
            tree.column(flexible_column, width=target_width)

    def widget_leave(self):
        self.menubar_unpost()
        self.hide_tooltip()

    def motion_on_widget(self,event,message=None):
        self.hide_tooltip()
        widget = event.widget

        try:
            if self.type_info_or_help[widget,message] is False:
                #info
                allowed=self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_INFO)
            else:
                #help
                allowed=self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_HELP)
        except:
            allowed=False

        if allowed:
            if message:
                self.tooltip_message[str(widget)]=message
            self.tooltip_show_after_widget = self.main.after(
                self.TOOLTIP_DELAY_MS, self.show_tooltip_widget, event
            )

    def motion_on_groups_tree(self,event):
        self.hide_tooltip()
        if not self.block_processing_stack:
            if self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_INFO):
                self.tooltip_show_after_groups = self.main.after(
                    self.TOOLTIP_DELAY_MS, self.show_tooltip_groups, event
                )

    def motion_on_folder_tree(self,event):
        self.hide_tooltip()
        if not self.block_processing_stack:
            if self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_INFO):
                self.tooltip_show_after_folder = self.main.after(
                    self.TOOLTIP_DELAY_MS, self.show_tooltip_folder, event
                )

    def configure_tooltip(self,widget):
        self.tooltip_lab_configure(text=self.tooltip_message[str(widget)])

    def adaptive_tooltip_geometry(self,event):
        x,y = self.tooltip_wm_geometry().split('+')[0].split('x')
        x_int=int(x)
        y_int=int(y)

        size_combo,x_main_off,y_main_off = self.main_wm_geometry().split('+')
        x_main_size,y_main_size = size_combo.split('x')

        x_middle = int(x_main_size)/2+int(x_main_off)
        y_middle = int(y_main_size)/2+int(y_main_off)

        if event.x_root>x_middle:
            x_mod = -x_int -20
        else:
            x_mod = 20

        if event.y_root>y_middle:
            y_mod = -y_int -5
        else:
            y_mod = 5

        self.tooltip_wm_geometry("+%d+%d" % (event.x_root + x_mod, event.y_root + y_mod))

    def show_tooltip_widget(self,event):
        self.tooltip_show_after_widget = None
        self.menubar_unpost()

        self.configure_tooltip(event.widget)

        self.tooltip_deiconify()
        self.adaptive_tooltip_geometry(event)

    def show_tooltip_groups(self,event):
        self.tooltip_show_after_groups = None
        self.menubar_unpost()

        tree = event.widget
        col=tree.identify_column(event.x)
        if col:
            colname=tree.column(col,'id')
            if tree.identify("region", event.x, event.y) == 'heading':
                if colname in ('path','size_h','file','instances_h','ctime_h'):
                    if self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_HELP):
                        self.tooltip_lab_configure(text='Sort by %s' % self.org_label[colname])
                        self.tooltip_deiconify()
                else:
                    self.hide_tooltip()

            elif item := tree.identify('item', event.x, event.y):
                try:
                    kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.groups_tree_item_to_data[item]

                    if col=="#0" :
                        if pathnr:
                            if kind==self.FILE:
                                self.tooltip_lab_configure(text='%s - %s' % (pathnr+1,dude_core.scanned_paths[pathnr]) )
                                self.tooltip_deiconify()
                        else:
                            if kind==self.FILE:
                                self.tooltip_lab_configure(text=f'{pathnr+1} = {dude_core.scanned_paths[pathnr]}' )
                                self.tooltip_deiconify()
                            else:
                                group_id=item
                                if self.operation_mode:
                                    self.tooltip_lab_configure(text='GROUP: %s' % group_id )
                                else:
                                    self.tooltip_lab_configure(text=STR('File hash:') + ' %s' % group_id )

                                self.tooltip_deiconify()

                    elif col:
                        coldata=tree.set(item,col)

                        if colname=="file":
                            if self.operation_mode==MODE_GPS:
                                if self.sel_path_full :
                                    try:
                                        gps = dude_core.scan_results_image_to_gps[(dev,inode)]

                                        self.tooltip_lab_configure(text=coldata + '\nGPS:' + str(gps) )

                                    except Exception as e :
                                        self.tooltip_lab_configure(text='GPS error:' + str(e))
                            else:
                                self.tooltip_lab_configure(text=coldata)

                            self.tooltip_deiconify()
                        else:
                            if coldata:
                                self.tooltip_lab_configure(text=coldata)
                                self.tooltip_deiconify()

                            else:
                                self.hide_tooltip()

                except Exception as mte:
                    print(f'show_tooltip_groups:{mte}')

        self.adaptive_tooltip_geometry(event)

    def show_tooltip_folder(self,event):
        self.tooltip_show_after_folder = None
        self.menubar_unpost()

        tree = event.widget
        col=tree.identify_column(event.x)
        if col:
            colname=tree.column(col,'id')
            if tree.identify("region", event.x, event.y) == 'heading':
                if colname in ('size_h','file','instances_h','ctime_h'):
                    if self.cfg_get_bool(CFG_KEY_SHOW_TOOLTIPS_HELP):
                        self.tooltip_lab_configure(text='Sort by %s' % self.org_label[colname])
                        self.tooltip_deiconify()
                else:
                    self.hide_tooltip()
            elif item := tree.identify('item', event.x, event.y):

                coldata=''
                kind=tree.set(item,3)
                if kind==self.LINK:
                    coldata='(soft-link)'
                elif kind==self.DIRLINK:
                    coldata='(directory soft-link)'

                if col=="#0" :
                    pass
                elif col:
                    coldata = coldata + ' ' + tree.set(item,col)

                if self.operation_mode==MODE_GPS:
                    if colname=="file":
                        if self.sel_path_full :
                            try:
                                #kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.folder_tree_item_to_data[item]
                                dev = tree.set(item,'dev')
                                inode = tree.set(item,'inode')
                                gps = dude_core.scan_results_image_to_gps[(int(dev),int(inode))]

                                self.tooltip_lab_configure(text=coldata + '\nGPS:' + str(gps) )
                                self.tooltip_deiconify()

                            except Exception as e :
                                self.tooltip_lab_configure(text=coldata)
                                self.tooltip_deiconify()

                    else:
                        if coldata:
                            self.tooltip_lab_configure(text=coldata)
                            self.tooltip_deiconify()

                else:
                    if coldata:
                        self.tooltip_lab_configure(text=coldata)
                        self.tooltip_deiconify()
                    else:
                        self.hide_tooltip()


        self.adaptive_tooltip_geometry(event)

    def _cancel_tooltip_callbacks(self):
        for attribute in (
            'tooltip_show_after_widget',
            'tooltip_show_after_groups',
            'tooltip_show_after_folder',
        ):
            callback_id = getattr(self, attribute)
            if callback_id:
                try:
                    self.main.after_cancel(callback_id)
                except TclError:
                    pass
                setattr(self, attribute, None)

    def hide_tooltip(self):
        self._cancel_tooltip_callbacks()
        self.tooltip_withdraw()

    def status_main(self,text='',image='',do_log=True):
        if text != self.status_curr_text:

            self.status_curr_text=text
            self.status_line_lab_configure(text=text,image=image,compound='left')

            if do_log and text:
                l_info('STATUS:%s',text)
            self.status_line_lab_update()

    def status_main_win(self,text='',image='',do_log=True):
        self.status_main(text.replace('\\\\',chr(92)).replace('\\\\',chr(92)),image,do_log)

    def menu_enable(self):
        norm = self.menubar_norm
        try:
            self.menu_state_stack_pop()
            if not self.menu_state_stack and not self.block_processing_stack:
                norm('file')
                norm('navigation')
                norm('help')
        except Exception as e:
            l_error(f'menu_enable error:{e}')
        self.toolbar_refresh()

    def menu_disable(self):
        disable = self.menubar_disable

        self.menu_state_stack_append('x')
        disable('file')
        disable('navigation')
        disable('help')
        self.toolbar_refresh()

    def toolbar_refresh(self):
        buttons=getattr(self,'toolbar_buttons',None)
        if not buttons:
            return

        busy=bool(self.block_processing_stack or self.menu_state_stack)
        selected_actions_enabled=bool(getattr(self,'sel_item',None)) and not busy
        states={
            'scan':'disabled' if busy else 'normal',
            'save_csv':'normal' if selected_actions_enabled else 'disabled',
            'settings':'disabled' if busy else 'normal',
            'license':'disabled' if busy else 'normal',
            'about':'disabled' if busy else 'normal',
        }
        for key,state in states.items():
            button=buttons.get(key)
            if button is not None:
                try:
                    button.configure(state=state)
                except TclError:
                    pass

    def reset_sels(self):
        self.sel_path_full = ''
        self.sel_pathnr = None
        self.sel_path = None
        self.sel_file = None
        self.sel_group_id = None
        self.sel_item = None
        self.toolbar_refresh()

        self.sel_tree=self.groups_tree

        self.sel_kind = None

    def delete_window_wrapper(self):
        if (
            not self.block_processing_stack
            or all(
                caller and caller.startswith('pre_show:')
                for caller in self.block_processing_stack
            )
        ):
            self.exit()
        else:
            self.status(STR('WM_DELETE_WINDOW NOT exiting ...'))

    def exit(self):
        try:
            self.cfg.set('main',str(self.main.geometry()),section='geometry')
            coords=self.paned.sash_coord(0)
            self.hide_preview(False)
            self.cfg.set('sash_coord',str(coords[1]),section='geometry')
            self.cfg.write()
        except Exception as e:
            l_error(e)

        self.status(STR('exiting ...'))
        #self.main.withdraw()
        sys.exit(0)

    def finder_wrapper_show(self):
        tree=self.sel_tree

        self.find_dialog_shown=True

        scope_info = STR('Scope: All groups.') if self.sel_tree==self.groups_tree else STR('Scope: Selected directory.')
        tree_index = self.tree_index[tree]

        cfg_key = CFG_KEY_FIND_STRING_0 if tree_index==0 else CFG_KEY_FIND_STRING_1
        cfg_key_re = CFG_KEY_FIND_RE_0 if tree_index==0 else CFG_KEY_FIND_RE_1

        if tree in self.find_by_tree:
            initialvalue=self.find_by_tree[tree]
        else:
            initialvalue=self.cfg.get(cfg_key)

        if tree in self.find_by_tree_re:
            initialvalue_re=self.find_by_tree_re[tree]
        else:
            initialvalue_re=self.cfg.get(cfg_key_re)

        if self.sel_tree==self.groups_tree:
            self.get_find_dialog_on_groups().show(STR('Find'),scope_info,initial=initialvalue,checkbutton_text=' ' + STR('treat as a regular expression'),checkbutton_initial=initialvalue_re)
            self.find_by_tree[tree]=self.find_dialog_on_groups.entry.get()
            self.find_by_tree_re[tree]=self.find_dialog_on_groups.check_val.get()
        else:
            self.get_find_dialog_on_folder().show(STR('Find'),scope_info,initial=initialvalue,checkbutton_text=' ' + STR('treat as a regular expression'),checkbutton_initial=initialvalue_re)
            self.find_by_tree[tree]=self.find_dialog_on_folder.entry.get()
            self.find_by_tree_re[tree]=self.find_dialog_on_folder.check_val.get()

        self.cfg.set(cfg_key,self.find_by_tree[tree])
        self.cfg.set_bool(cfg_key_re,self.find_by_tree_re[tree])

        self.find_dialog_shown=False
        tree.focus_set()

    def find_prev_from_dialog(self,expression,use_reg_expr):
        self.find_items(expression,use_reg_expr)
        self.select_find_result(-1)

    def find_prev(self):
        if not self.find_result or self.find_tree!=self.sel_tree or self.find_params_changed:
            self.find_params_changed=True
            self.find_result_index=0
            self.finder_wrapper_show()
        else:
            self.select_find_result(-1)

    def find_next_from_dialog(self,expression,use_reg_expr):
        self.find_items(expression,use_reg_expr)
        self.select_find_result(1)

    def find_next(self):
        if not self.find_result or self.find_tree!=self.sel_tree or self.find_params_changed:
            self.find_params_changed=True
            self.find_result_index=0
            self.finder_wrapper_show()
        else:
            self.select_find_result(1)

    def find_mod(self,expression,use_reg_expr):
        if self.use_reg_expr_prev!=use_reg_expr or self.find_expression_prev!=expression:
            self.use_reg_expr_prev=use_reg_expr
            self.find_expression_prev=expression
            self.find_params_changed=True
            self.find_result_index=0

    @restore_status_line
    def find_items(self,expression,use_reg_expr):
        self.status(STR('finding ...'))

        self_files_of_groups_filtered_by_mode = self.files_of_groups_filtered_by_mode

        groups_shown = list(self_files_of_groups_filtered_by_mode.keys())

        if self.find_params_changed or self.find_tree != self.sel_tree:
            self.find_result=()

            self.find_tree=self.sel_tree

            items=[]
            items_append = items.append

            self_item_full_path = self.item_full_path

            if expression:
                if self.sel_tree==self.groups_tree:
                    group_range = self.tree_children[self.groups_tree]

                    try:
                        for group_item in group_range:
                            if group_item in groups_shown:
                                sub_items = self_files_of_groups_filtered_by_mode[group_item]

                                for item in self.tree_children_sub[group_item]:
                                    fullpath = self_item_full_path(item)
                                    if (use_reg_expr and search(expression,fullpath)) or (not use_reg_expr and fnmatch(fullpath,expression) ):
                                        kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.groups_tree_item_to_data[item]
                                        if (dev,inode) in sub_items:
                                            items_append(item)
                    except Exception as e:
                        try:
                            self.info_dialog_on_find[self.find_tree].show('Error',str(e))
                        except Exception as e2:
                            print(e2)
                        return
                else:
                    try:
                        for item in self.current_folder_items:
                            file = self.current_folder_items_dict[item][0]

                            if (use_reg_expr and search(expression,file)) or (not use_reg_expr and fnmatch(file,expression) ):
                                items_append(item)
                    except Exception as e:
                        self.info_dialog_on_find[self.find_tree].show('Error',str(e))
                        return
            if items:
                self.find_result=tuple(items)
                self.find_params_changed=False
            else:
                self.find_result=()
                scope_info = STR('Scope: All groups.') if self.find_tree==self.groups_tree else STR('Scope: Selected directory.')
                self.info_dialog_on_find[self.find_tree].show(scope_info,STR('No files found.'))

    def select_find_result(self,mod):
        if self.find_result:
            #print(f'{self.find_result=}')
            items_len=len(self.find_result)
            self.find_result_index+=mod
            next_item=self.find_result[self.find_result_index%items_len]

            self.semi_selection(self.find_tree,next_item)

            self.tree_see_wrapper(self.find_tree,next_item)

            if self.find_tree==self.groups_tree:
                self.groups_tree_sel_change(next_item)
            else:
                self.folder_tree_sel_change(next_item)

            if mod>0:
                self.status(STR('Find next') + ' ' + str(self.find_expression_prev) )
            else:
                self.status(STR('Find prev') + ' ' + str(self.find_expression_prev) )

    def tag_toggle_selected(self,tree, *items):
        self_FILE=self.FILE
        self_HASH_GROUP=self.HASH_GROUP
        self_invert_mark=self.invert_mark

        self_groups_tree_item=self.groups_tree.item
        self_folder_tree_item=self.folder_tree.item
        tree_set=tree.set

        for item in items:
            if tree_set(item,'kind')==self_FILE:
                self_invert_mark(item, self.groups_tree)
                try:
                    self_folder_tree_item(item,tags=self_groups_tree_item(item)['tags'])
                except Exception :
                    pass
            elif tree_set(item,'kind')==self_HASH_GROUP:
                self.tag_toggle_selected(tree, *self.tree_children_sub[item] )

        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    @block
    def goto_next_prev_group(self,direction):
        status = STR('selecting next group') if direction==1 else STR('selecting prev group')

        tree=self.groups_tree
        self_HASH_GROUP = self.HASH_GROUP
        tree_set = tree.set

        if not self.sel_item:
            self.status(STR('no items'))
            return

        self_sel_item = current_item = self.sel_item if tree_set(self.sel_item,'kind')==self_HASH_GROUP else self.sel_group_id

        move_dict = self.my_next_dict[tree] if direction==1 else self.my_prev_dict[tree]

        while current_item:
            current_item = move_dict[current_item]

            if tree_set(current_item,'kind')==self_HASH_GROUP:
                self.group_select_and_focus_child(current_item)
                self.status(status)

                break
            if current_item==self_sel_item:
                self.status('%s ... (no file)' % status)
                break

    @block
    def goto_next_prev_duplicate_in_folder(self,direction):
        status = STR('selecting next duplicate in folder') if direction==1 else STR('selecting prev duplicate in folder')

        tree=self.folder_tree

        current_item = self.sel_item
        self_sel_item = self.sel_item

        tree_set = tree.set

        self_FILE = self.FILE

        move_dict = self.my_next_dict[tree] if direction==1 else self.my_prev_dict[tree]

        while current_item:
            current_item = move_dict[current_item]

            if tree_set(current_item,'kind')==self_FILE:
                self.semi_selection(tree,current_item)
                self.tree_see_wrapper(tree,current_item)
                self.folder_tree_sel_change(current_item)
                self.status(status)
                break

            if current_item==self_sel_item:
                self.status('%s ... (no file)' % status)
                break

    @catched
    def goto_first_last_group(self,index):
        if children := self.tree_children[self.groups_tree]:
            if next_item:=children[index]:
                self.group_select_and_focus_child(next_item)

    @catched
    def goto_first_last_dir_entry(self,index):
        if children := self.current_folder_items:
            if next_item:=children[index]:
                self.semi_selection(self.folder_tree,next_item)
                self.folder_tree_sel_change(next_item)
                self.folder_tree_see(next_item)
                self.folder_tree.update()

    @catched
    def key_release(self,event):
        try:
            tree,key=event.widget,event.keysym

            if key=="Next":
                item=tree.focus()
                children=tree.get_children(item)
                children_len=len(children)
        except Exception as e :
            #print(e)
            pass

    @catched
    def key_press(self,event):
        if not self.block_processing_stack:
            self.main_unbind_class('Treeview','<KeyPress>')

            self.hide_tooltip()
            self.menubar_unpost()
            self.popup_groups_unpost()
            self.popup_folder_unpost()

            tree,key=event.widget,event.keysym
            try:
                item=tree.focus()

                if not item:
                    if children:=self.tree_children[tree]:
                        item=children[0]

                if key in ("Up","Down"):
                    if item:
                        direction = 1 if key=='Down' else -1
                        new_item = self.my_next_dict[tree][item] if key=='Down' else self.my_prev_dict[tree][item]

                        if new_item:
                            tree.focus(new_item)
                            self.tree_see_wrapper(tree,new_item,direction)

                            if tree==self.groups_tree:
                                self.groups_tree_sel_change(new_item)
                            else:
                                self.folder_tree_sel_change(new_item)

                elif key in ("Prior","Next"):
                    if tree==self.groups_tree:
                        self.goto_next_prev_group(self.KEY_DIRECTION[key])
                    else:
                        self.goto_next_prev_duplicate_in_folder(self.KEY_DIRECTION[key])
                elif key in ("Home","End"):
                    if tree==self.groups_tree:
                        self.goto_first_last_group(self.KEY_DIRECTION[key])
                    else:
                        self.goto_first_last_dir_entry(self.KEY_DIRECTION[key])
                elif key == "space":
                    if item:
                        if tree==self.groups_tree:
                            if self.sel_kind==self.HASH_GROUP:
                                self.tag_toggle_selected(tree,*self.tree_children_sub[item])
                            else:
                                self.tag_toggle_selected(tree,item)
                        else:
                            self.tag_toggle_selected(tree,item)
                elif key == "Tab":
                    self.other_tree[tree].focus_set()
                elif key in ('KP_Multiply','asterisk'):
                    self.mark_on_all(self.invert_mark)
                else:
                    event_str=str(event)

                    #print(event.alt)

                    alt_pressed = ('0x20000' in event_str) if windows else ('Mod1' in event_str or 'Mod5' in event_str)
                    ctrl_pressed = 'Control' in event_str
                    shift_pressed = 'Shift' in event_str

                    if key=='F3':
                        if shift_pressed:
                            self.find_prev()
                        else:
                            self.find_next()
                    elif key == "Right":
                        self.goto_next_mark(tree,1,shift_pressed)
                    elif key == "Left":
                        self.goto_next_mark(tree,-1,shift_pressed)
                    elif key in ('KP_Add','plus'):
                        self.mark_expression(self.set_mark,STR('Mark files'),ctrl_pressed)
                    elif key in ('KP_Subtract','minus'):
                        self.mark_expression(self.unset_mark,STR('Unmark files'),ctrl_pressed)
                    elif key == "Delete":
                        if tree==self.groups_tree:
                            self.process_files_in_groups_wrapper(DELETE,ctrl_pressed)
                        else:
                            self.process_files_in_folder_wrapper(DELETE,self.sel_kind in (self.DIR,self.DIRLINK))
                    elif key == "Insert":
                        if not self.operation_mode:
                            action = WIN_LNK if shift_pressed and alt_pressed and windows else HARDLINK if shift_pressed else SOFTLINK

                            if tree==self.groups_tree:
                                self.process_files_in_groups_wrapper(action,ctrl_pressed)
                            else:
                                self.process_files_in_folder_wrapper(action,self.sel_kind in (self.DIR,self.DIRLINK))
                    elif key=='F5':
                        self.goto_max_folder(1,-1 if shift_pressed else 1)
                    elif key=='F6':
                        self.goto_max_folder(0,-1 if shift_pressed else 1)
                    elif key=='F7':
                        self.goto_max_group(1,-1 if shift_pressed else 1)
                    elif key=='F8':
                        self.goto_max_group(0,-1 if shift_pressed else 1)
                    elif key=='F9':
                        self.show_preview()
                    elif key=='F11':
                        self.hide_preview()
                    elif key=='BackSpace':
                        self.go_to_parent_dir()
                    elif key in ('i','I'):
                        if ctrl_pressed:
                            self.mark_on_all(self.invert_mark)
                        else:
                            if tree==self.groups_tree:
                                self.mark_in_group(self.invert_mark)
                            else:
                                self.mark_in_folder(self.invert_mark)
                    elif key in ('s','S'):
                        self.scan_dialog_show()
                    elif key in ('o','O'):
                        if ctrl_pressed:
                            if shift_pressed:
                                self.mark_all_by_ctime('oldest',self.unset_mark)
                            else:
                                self.mark_all_by_ctime('oldest',self.set_mark)
                        else:
                            if tree==self.groups_tree:
                                self.mark_in_group_by_ctime('oldest',self.invert_mark)
                    elif key in ('y','Y'):
                        if ctrl_pressed:
                            if shift_pressed:
                                self.mark_all_by_ctime('youngest',self.unset_mark)
                            else:
                                self.mark_all_by_ctime('youngest',self.set_mark)
                        else:
                            if tree==self.groups_tree:
                                self.mark_in_group_by_ctime('youngest',self.invert_mark)
                    elif key in ('c','C'):
                        if ctrl_pressed:
                            if shift_pressed:
                                self.clip_copy_file()
                            else:
                                self.clip_copy_full_path_with_file()
                        else:
                            self.clip_copy_full()

                    elif key in ('a','A'):
                        if tree==self.groups_tree:
                            if ctrl_pressed:
                                self.mark_on_all(self.set_mark)
                            else:
                                self.mark_in_group(self.set_mark)
                        else:
                            self.mark_in_folder(self.set_mark)

                    elif key in ('n','N'):
                        if tree==self.groups_tree:
                            if ctrl_pressed:
                                self.mark_on_all(self.unset_mark)
                            else:
                                self.mark_in_group(self.unset_mark)
                        else:
                            self.mark_in_folder(self.unset_mark)
                    elif key in ('d','D'):
                        if tree==self.folder_tree:
                            if shift_pressed:
                                self.sel_dir(self.unset_mark)
                            else:
                                self.sel_dir(self.set_mark)

                    elif key in ('r','R'):
                        if tree==self.folder_tree:

                            self.tree_folder_update()
                            self.folder_tree.focus_set()
                            try:
                                self.folder_tree.focus(self.sel_item)
                            except Exception :
                                pass
                    elif key in self.reftuple1:
                        index = self.reftuple1.index(key)

                        if index<len(dude_core.scanned_paths):
                            if tree==self.groups_tree:
                                self.action_on_path(dude_core.scanned_paths[index],self.set_mark,ctrl_pressed)
                    elif key in self.reftuple2:
                        index = self.reftuple2.index(key)

                        if index<len(dude_core.scanned_paths):
                            if tree==self.groups_tree:
                                self.action_on_path(dude_core.scanned_paths[index],self.unset_mark,ctrl_pressed)
                    elif key in ('KP_Divide','slash'):
                        if tree==self.groups_tree:
                            self.mark_subpath(self.set_mark,True)
                    elif key=='question':
                        if tree==self.groups_tree:
                            self.mark_subpath(self.unset_mark,True)
                    elif key in ('f','F'):
                        self.finder_wrapper_show()
                    elif key=='Return':
                        if item:
                            self.tree_action(alt_pressed)
                    elif key=='F1':
                        self.get_about_dialog().show()
                    elif key=='F2':
                        self.get_settings_dialog().show()
                    elif key=='F12':
                        if tree==self.groups_tree:
                            self.hide_group()

            except Exception as e:
                l_error(f'key_press error:{e}')
                self.get_info_dialog_on_main().show('INTERNAL ERROR',f'key_press {key}\n' + str(e))

            self.main_bind_class('Treeview','<KeyPress>', self.key_press )

    def go_to_parent_dir(self):
        if self.sel_path_full :
            if self.two_dots_condition(self.sel_path_full):
                self.folder_tree.focus_set()
                head,tail=path_split(self.sel_path_full)
                self.enter_dir(normpath(str(Path(self.sel_path_full).parent.absolute())),tail)

    def tree_see_wrapper(self,tree,node,direction=0):
        offset = self.rows_offset[tree]

        downnode=upnode=node

        first = self.first_node[tree]

        prev_d = self.my_prev_dict[tree]
        next_d = self.my_next_dict[tree]

        while offset:
            offset-=1

            if upnode!=first:
                upnode = prev_d[upnode]
            else:
                direction=0

            downcandidate = next_d[downnode]
            if downcandidate!=first:
                downnode = downcandidate
            else:
                direction=0

        if direction<=0:
            tree.see(upnode)
            tree.update()
        if direction>=0:
            tree.see(downnode)
            tree.update()

    def group_select_and_focus(self,group_id,try_to_show_all=False):
        if try_to_show_all:
            self.groups_tree_see(self.tree_children_sub[group_id][-1])
            self.groups_tree.update()

        self.groups_tree.focus_set()
        self.groups_tree_focus(group_id)
        self.groups_tree_see(group_id)

        self.groups_tree.update()
        self.groups_tree_sel_change(group_id)

    def group_select_and_focus_child(self,group_id):
        self.groups_tree.focus_set()

        self.groups_tree_see(self.tree_children_sub[group_id][-1])
        self.groups_tree.update()

        tree = self.groups_tree
        first_child = self.my_next_dict[tree][group_id]

        self.selected[tree] = self.sel_item = first_child
        tree.focus(first_child)
        self.groups_tree_sel_change(first_child)
        self.tree_see_wrapper(tree,first_child)

    def tree_on_mouse_button_press(self,event,toggle=False):
        self.menubar_unpost()
        self.hide_tooltip()
        self.popup_groups_unpost()
        self.popup_folder_unpost()

        if not self.block_processing_stack:
            tree=event.widget

            region = tree.identify("region", event.x, event.y)

            if region == 'separator':
                return None

            if region == 'heading':
                if (colname:=tree.column(tree.identify_column(event.x),'id') ) in self.REAL_SORT_COLUMN:
                    self.column_sort_click(tree,colname)
            elif item:=tree.identify('item',event.x,event.y):
                tree.focus_set()
                tree.selection_remove(*tree.selection())

                self.selected[tree]=item
                tree.focus(item)

                if tree==self.groups_tree:
                    self.groups_tree_sel_change(item)
                else:
                    self.folder_tree_sel_change(item)

                if toggle:
                    self.tag_toggle_selected(tree,item)

                #prevents processing of expanding nodes
                #return "break"

        return "break"

    def preview_conf(self,event=None):
        if self.preview_shown:
            self.preview.update_idletasks()

            #z eventu czasami idzie lewizna (start bez obrazka)
            geometry = self.preview.geometry()
            self.cfg.set('preview',str(geometry),section='geometry')

            new_window_size = tuple([int(x) for x in geometry.split('+')[0].split('x')])

            if self.preview_photo_image_cache:
                self.preview_photo_image_cache.set_window_size(new_window_size,self.preview_label_txt.winfo_height())

            self.schedule_preview_update()

    def preview_focusin(self):
        self.main.focus_set()
        self.sel_tree.focus_set()

    def show_preview(self,user_action=True):
        self_preview = self.preview
        if not self.preview_photo_image_cache:
            self.preview_photo_image_cache = Image_Cache()

        if self.preview_shown:
            self_preview.lift()
            #self_preview.attributes('-topmost',True)
            #self_preview.after_idle(self_preview.attributes,'-topmost',False)
            self_preview.after_idle(self.preview_conf)
        else:
            self.preview_shown=True

            if cfg_geometry:=self.cfg_get('preview','800x600',section='geometry'):
                self_preview.geometry(cfg_geometry)

            self_preview.deiconify()

        if user_action:
            self.cfg.set_bool(CFG_KEY_SHOW_PREVIEW,True)

        self.cancel_preview_update()
        self.update_preview()

        self.main.focus_set()
        self.sel_tree.focus_set()
        self.toolbar_refresh()

    def read_image_now(self,path):
        if self.preview_photo_image_cache:
            self.preview_photo_image_cache.read_ahead_pools_insert(path)

            self_preview_photo_image_cache_cache_scaled_file = self.preview_photo_image_cache.cache_scaled_file
            self_preview_after=self.preview.after

            while path not in self_preview_photo_image_cache_cache_scaled_file:
                self_preview_after(10)

    def cancel_preview_update(self):
        if self.preview_update_after_id is not None:
            try:
                self.preview.after_cancel(self.preview_update_after_id)
            except TclError:
                pass
            self.preview_update_after_id = None

    def schedule_preview_update(self):
        if not self.preview_shown:
            return

        self.cancel_preview_update()
        self.preview_update_after_id = self.preview.after(
            self.PREVIEW_UPDATE_DELAY_MS,
            self._run_scheduled_preview_update,
        )

    def _run_scheduled_preview_update(self):
        self.preview_update_after_id = None
        if self.preview_shown:
            self.update_preview()

    def update_preview(self):
        if self.preview_shown:

            path = self.sel_full_path_to_file

            if path:
                head,ext = path_splitext(path)
                ext_lower = ext.lower()

                try:
                    file_size = stat(path).st_size
                except:
                    file_size = None

                if isdir(path) or not file_size:
                    self.preview_frame_txt.pack_forget()
                    self.preview_label_img.pack_forget()
                    self.preview_label_txt_configure(text='')
                    self.preview.title('Dude - Preview')

                elif ext_lower in IMAGES_EXTENSIONS:
                    self.preview_frame_txt.pack_forget()

                    self.read_image_now(path)

                    try:
                        image,text = self.preview_photo_image_cache.get_photo_image(path,self.main)

                        self.preview_label_img_configure(image=image)
                        self.preview_label_txt_configure(text=text)

                    except Exception as e:
                        self.preview_label_txt_configure(text=str(e))
                        self.preview.title(path)
                        self.preview_text.delete(1.0, 'end')
                    else:
                        self.preview_label_img.pack(fill='both',expand=1)
                        self.preview.title(path)

                elif ext_lower in TEXT_EXTENSIONS:
                    self.preview_label_img.pack_forget()
                    self.preview_text.delete(1.0, 'end')
                    if file_size<1024*1024*10:
                        try:
                            with open(path,'rt', encoding='utf-8', errors='ignore') as file:

                                cont_lines=file.readlines()
                                self.preview_label_txt_configure(text=STR('lines:') + f'{fnumber(len(cont_lines))}')
                                self.preview_text.insert('end', ''.join(cont_lines))
                        except Exception as e:
                            self.preview_label_txt_configure(text=str(e))
                            self.preview.title(path)
                            self.preview_frame_txt.pack_forget()
                        else:
                            self.preview_frame_txt.pack(fill='both',expand=1)
                            self.preview.title(path)
                    else:
                        self.preview_label_txt_configure(text=STR('file size > 10MB'))
                        self.preview.title(path)
                        self.preview_frame_txt.pack_forget()
                elif ext_lower in ('.pdf',):
                    self.preview_label_img.pack_forget()
                    self.preview_text.delete(1.0, 'end')
                    self.preview.title(path)
                    try:
                        reader = PdfReader(path)
                        pages = len(reader.pages)
                        text = reader.pages[0].extract_text().strip()
                        self.preview_label_txt_configure(text=STR('pdf - pages:') + f'{fnumber(pages)}')
                        self.preview_text.insert('end', text)

                    except Exception as e:
                        self.preview_label_txt_configure(text=STR('pdf read error:') + str(e))
                        self.preview_frame_txt.pack_forget()
                    else:
                        self.preview_frame_txt.pack(fill='both',expand=1)

                elif file_size<1024*1024*10:
                    self.preview_label_img.pack_forget()
                    self.preview_text.delete(1.0, 'end')

                    try:
                        with open(path,'rt', encoding='utf-8') as file:
                            cont_lines=file.readlines()
                            self.preview_label_txt_configure(text=STR('lines:') + f'{fnumber(len(cont_lines))}')
                            self.preview_text.insert('end', ''.join(cont_lines))
                    except UnicodeDecodeError:
                        self.preview_label_txt_configure(text=STR('Non-UTF.'))
                        self.preview.title(path)
                        self.preview_frame_txt.pack_forget()
                    except Exception as e:
                        self.preview_label_txt_configure(text=str(e))
                        self.preview.title(path)
                        self.preview_frame_txt.pack_forget()
                    else:
                        self.preview_frame_txt.pack(fill='both',expand=1)
                        self.preview.title(path)

                else:
                    self.preview_frame_txt.pack_forget()
                    self.preview_label_img.pack_forget()
                    self.preview_label_txt_configure(text=STR('unsupported format'))
                    self.preview.title(path)

            else:
                self.preview_frame_txt.pack_forget()
                self.preview_label_img.pack_forget()
                self.preview_label_txt_configure(text='')
                self.preview.title('Dude - ' + STR('Preview (no path)'))

    def hide_preview(self,user_action=True):
        self_preview = self.preview

        if self.preview_shown:
            self.cancel_preview_update()
            self.cfg.set('preview',str(self_preview.geometry()),section='geometry')

            if user_action:
                self.cfg.set_bool(CFG_KEY_SHOW_PREVIEW,False)

            self.preview_photo_image_cache.end()

            self.preview_photo_image_cache = None

        self.preview_label_txt_configure(text='')
        self.preview_label_img_configure(image='')
        self.preview_text.delete(1.0, 'end')
        self.preview_frame_txt.pack_forget()
        self.preview_label_img.pack_forget()

        self.preview_shown=False

        self_preview.withdraw()
        self.toolbar_refresh()

    def set_full_path_to_file_win(self):
        self.sel_full_path_to_file=str(Path(sep.join([self.sel_path_full,self.sel_file]))) if self.sel_path_full and self.sel_file else None

    def set_full_path_to_file_lin(self):
        #print('set_full_path_to_file_lin')
        self.sel_full_path_to_file=(self.sel_path_full+self.sel_file if self.sel_path_full=='/' else sep.join([self.sel_path_full,self.sel_file])) if self.sel_path_full and self.sel_file else None

    def sel_path_set(self,path):
        if self.sel_path_full != path:
            self.sel_path_full = path
            #print('self.sel_path_full')
            self.status_path_configure(text=self.sel_path_full)

            self.dominant_groups_folder={0:-1,1:-1}

    def read_ahead_by_image_cache(self, item,group_tree=True):
        #print('read_ahead_by_image_cache',item,group_tree)

        try:
            if group_tree:
                kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.groups_tree_item_to_data[item]
            else:
                file,kind,group_id = self.current_folder_items_dict[item]
        except:
            return None

        if file and not isdir(file):
            head,ext = path_splitext(file)
            ext_lower = ext.lower()

            if ext_lower in IMAGES_EXTENSIONS:
                try:
                    if group_tree:
                        path_full = self.item_full_path(item)
                    else:
                        path_full = normpath(abspath(self.sel_path_full + sep + file))

                    self.preview_photo_image_cache.read_ahead_pools_insert(path_full)

                    return path_full
                except Exception as e:
                    print('read_ahead_by_image_cache error',e)
                    return None

        return None

    @catched
    def preview_preload_groups_tree(self,item):
        #print('preview_preload_groups_tree')

        if self.preview_auto_update_bool:
            if self.preview_photo_image_cache:
                self_my_next_dict_groups_tree = self.my_next_dict[self.groups_tree]
                self_my_prev_dict_groups_tree = self.my_prev_dict[self.groups_tree]

                self_read_ahead_by_image_cache = self.read_ahead_by_image_cache

                path_full = self_read_ahead_by_image_cache(item)

                if path_full:
                    self.read_image_now(path_full)

                prev_item = next_item = item
                for i in range(self.preview_photo_image_cache.pre_and_next_range):

                    next_item = self_my_next_dict_groups_tree[next_item]
                    self_read_ahead_by_image_cache(next_item)

                    prev_item = self_my_prev_dict_groups_tree[prev_item]
                    self_read_ahead_by_image_cache(prev_item)

        self.schedule_preview_update()

    @catched
    def groups_tree_sel_change(self,item,force=False,change_status_line=True):
        gc_disable()

        self.sel_item = item

        if change_status_line :
            self.status()

        kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.groups_tree_item_to_data[item]

        #print(kind,size,group_id,pathnr,path,file,ctime,dev,inode)

        self.sel_file = file

        if self.sel_group_id != group_id:
            self.sel_group_id = group_id

            self.dominant_groups_index={0:-1,1:-1}

        if path!=self.sel_path or force or pathnr!=self.sel_pathnr:
            if self.find_tree==self.folder_tree:
                self.find_result=()

            if pathnr is not None: #non group_id node , may be 0
                self.sel_pathnr,self.sel_path = pathnr,path
                self.sel_path_set(dude_core.scanned_paths[pathnr]+path)
            else :
                self.sel_pathnr,self.sel_path = None,None
                self.sel_path_set(None)

        self.set_full_path_to_file()

        self.sel_kind = kind

        self.preview_preload_groups_tree(item)

        if kind==self.FILE:
            self.tree_folder_update()
        else:
            self.tree_folder_update_none()

        gc_enable()
        self.toolbar_refresh()

    @catched
    def preview_preload_folder_tree(self,item):
        if self.preview_auto_update_bool:
            if self.preview_photo_image_cache:
                self_my_next_dict_folder_tree = self.my_next_dict[self.folder_tree]
                self_my_prev_dict_folder_tree = self.my_prev_dict[self.folder_tree]

                self_read_ahead_by_image_cache = self.read_ahead_by_image_cache

                path_full = self_read_ahead_by_image_cache(item,False)

                if path_full:
                    self.read_image_now(path_full)

                prev_item = next_item = item
                for i in range(self.preview_photo_image_cache.pre_and_next_range):
                    next_item = self_my_next_dict_folder_tree[next_item]
                    self_read_ahead_by_image_cache(next_item,False)

                    prev_item = self_my_prev_dict_folder_tree[prev_item]
                    self_read_ahead_by_image_cache(prev_item,False)

        self.schedule_preview_update()

    @catched
    def folder_tree_sel_change(self,item,change_status_line=True):
        #print('folder_tree_sel_change',item,change_status_line)

        gc_disable()

        self.sel_item = item

        self.sel_file,self.sel_kind,self.sel_group_id = self.current_folder_items_dict[item]

        kind = self.sel_kind

        self.set_full_path_to_file()

        if kind==self.FILE:
            if change_status_line: self.status('')
            self.groups_tree_update(item)
        else:
            if change_status_line:
                if kind==self.LINK:
                    self.status(readlink(self.sel_full_path_to_file),self.icon_softlink_target)
                    #if windows:
                    #    dont work either
                    #    self.status(os.path.realpath(self.sel_full_path_to_file),self.icon_softlink_target ,do_log=False)
                    #else:

                elif kind==self.SINGLEHARDLINKED:
                    self.status(STR('file with hardlinks'))
                elif kind==self.DIRLINK:
                    self.status(readlink(self.sel_full_path_to_file),self.icon_softlink_dir_target)
                else:
                    self.status('')

            self.folder_tree.update()

            self.groups_tree_update_none()

        self.preview_preload_folder_tree(item)

        gc_enable()
        self.toolbar_refresh()

    def menubar_unpost(self):
        for menu_name in ('file_cascade','navi_cascade','help_cascade'):
            menu=getattr(self,menu_name,None)
            if menu is not None:
                try:
                    menu.unpost()
                except TclError:
                    pass

    def context_menu_show(self,event):
        tree=event.widget

        if tree.identify("region", event.x, event.y) == 'heading':
            return

        if self.block_processing_stack:
            return

        tree.focus_set()
        self.tree_on_mouse_button_press(event)
        tree.update()

        item_actions_state=('disabled','normal')[self.sel_item is not None]

        pop=self.popup_groups if tree==self.groups_tree else self.popup_folder

        pop.delete(0,'end')

        pop_add_separator = pop.add_separator
        pop_add_cascade = pop.add_cascade
        pop_add_command = pop.add_command

        file_actions_state=('disabled',item_actions_state)[self.sel_kind in (self.FILE,self.SINGLE,self.SINGLEHARDLINKED) ]
        file_or_dir_actions_state=('disabled',item_actions_state)[self.sel_kind in (self.FILE,self.SINGLE,self.SINGLEHARDLINKED,self.DIR,self.DIRLINK,self.UPDIR,self.HASH_GROUP) ]

        parent_dir_state = ('disabled','normal')[self.two_dots_condition(self.sel_path_full) and self.sel_kind!=self.HASH_GROUP]

        if tree==self.groups_tree:
            self_tagged = self.tagged
            anything_tagged = bool(self_tagged)
            self_tree_children_sub = self.tree_children_sub\

            any_not_marked_group = bool(self.sel_group_id) and any( {True for item in self_tree_children_sub[self.sel_group_id] if item not in self_tagged} )
            any_marked_group = bool(self.sel_group_id) and any( {True for item in self_tree_children_sub[self.sel_group_id] if item in self_tagged} )
            any_not_marked = any( {True for group_id in self.tree_children[self.groups_tree] for item in self_tree_children_sub[group_id] if item not in self_tagged} )

            any_mark_in_curr_group = bool(self.sel_group_id) and any( {True for item in self.tree_children_sub[self.sel_group_id] if item in self_tagged} )
            any_mark_in_curr_group_state = ('disabled','normal')[any_mark_in_curr_group]
            any_mark_in_curr_group_state_and_group = ('disabled','normal')[any_mark_in_curr_group and not self.operation_mode]

            any_not_mark_in_curr_group = bool(self.sel_group_id) and any( {True for item in self.tree_children_sub[self.sel_group_id] if item not in self_tagged} )
            any_not_mark_in_curr_group_state = ('disabled','normal')[any_not_mark_in_curr_group]


            non_group_mode_state_mark=('disabled','normal')[any_not_marked_group and self.operation_mode in (MODE_SIMILARITY,MODE_GPS)]
            non_group_mode_state_unmark=('disabled','normal')[any_marked_group and self.operation_mode in (MODE_SIMILARITY,MODE_GPS)]

            non_group_mode_state_mark_all=('disabled','normal')[any_not_marked and self.operation_mode in (MODE_SIMILARITY,MODE_GPS)]
            non_group_mode_state_unmark_all=('disabled','normal')[anything_tagged and self.operation_mode in (MODE_SIMILARITY,MODE_GPS)]

            c_local = Menu(pop,tearoff=0,bg=self.bg_color)
            c_local_add_command = c_local.add_command
            c_local_add_separator = c_local.add_separator
            c_local_add_cascade = c_local.add_cascade
            c_local_entryconfig = c_local.entryconfig

            c_local_add_command(label = STR("Toggle Mark"),  command = lambda : self.tag_toggle_selected(tree,self.sel_item),accelerator="space", image = self.ico_empty,compound='left')
            c_local_add_separator()
            c_local_add_command(label = STR("Mark all files"),        command = lambda : self.mark_in_group(self.set_mark),accelerator="A", image = self.ico_empty,compound='left',state = any_not_mark_in_curr_group_state)
            c_local_add_command(label = STR("Unmark all files"),        command = lambda : self.mark_in_group(self.unset_mark),accelerator="N", image = self.ico_empty,compound='left', state = any_mark_in_curr_group_state)
            c_local_add_separator()
            c_local_add_command(label = STR('Mark By expression') + ' ...',command = lambda : self.mark_expression(self.set_mark,STR('Mark files'),False),accelerator="+", image = self.ico_empty,compound='left',state = any_not_mark_in_curr_group_state)
            c_local_add_command(label = STR('Unmark By expression') +' ...',command = lambda : self.mark_expression(self.unset_mark,STR('Unmark files'),False),accelerator="-", image = self.ico_empty,compound='left', state = any_mark_in_curr_group_state)
            c_local_add_separator()
            c_local_add_command(label = STR("Toggle mark on oldest file"),     command = lambda : self.mark_in_group_by_ctime('oldest',self.invert_mark),accelerator="O", image = self.ico_empty,compound='left')
            c_local_add_command(label = STR("Toggle mark on youngest file"),   command = lambda : self.mark_in_group_by_ctime('youngest',self.invert_mark),accelerator="Y", image = self.ico_empty,compound='left')
            c_local_add_separator()
            c_local_add_command(label = STR("Invert marks"),   command = lambda : self.mark_in_group(self.invert_mark),accelerator="I", image = self.ico_empty,compound='left')
            c_local_add_separator()

            mark_cascade_path = Menu(c_local, tearoff = 0,bg=self.bg_color)
            unmark_cascade_path = Menu(c_local, tearoff = 0,bg=self.bg_color)

            row=0
            for path in dude_core.scanned_paths:
                mark_cascade_path.add_command(image=self.icon_nr[row], label = path, compound = 'left',command  = lambda pathpar=path: self.action_on_path(pathpar,self.set_mark,False),accelerator=str(row+1)  )
                unmark_cascade_path.add_command(image=self.icon_nr[row], label = path, compound = 'left', command  = lambda pathpar=path: self.action_on_path(pathpar,self.unset_mark,False),accelerator="Shift+"+str(row+1)  )
                row+=1

            c_local_add_command(label = STR("Mark on specified directory ..."),   command = lambda : self.mark_subpath(self.set_mark,False), image = self.ico_empty,compound='left')
            c_local_add_command(label = STR("Unmark on specified directory ..."),   command = lambda : self.mark_subpath(self.unset_mark,False), image = self.ico_empty,compound='left')
            c_local_add_separator()

            c_local_add_cascade(label = STR("Mark on scan path"),             menu = mark_cascade_path, image = self.ico_empty,compound='left')
            c_local_add_cascade(label = STR("Unmark on scan path"),             menu = unmark_cascade_path, image = self.ico_empty,compound='left')
            c_local_add_separator()

            c_local_add_command(label = STR("Mark biggest files"),             command = lambda : self.mark_in_group_by_size(self.set_mark,True), image = self.ico_empty,compound='left',state = non_group_mode_state_mark)
            c_local_add_command(label = STR("Unmark biggest files"),             command = lambda : self.mark_in_group_by_size(self.unset_mark,True), image = self.ico_empty,compound='left',state =  non_group_mode_state_unmark)
            c_local_add_separator()

            c_local_add_command(label = STR("Mark smallest files"),             command = lambda : self.mark_in_group_by_size(self.set_mark,False), image = self.ico_empty,compound='left',state = non_group_mode_state_mark)
            c_local_add_command(label = STR("Unmark smallest files"),             command = lambda : self.mark_in_group_by_size(self.unset_mark,False), image = self.ico_empty,compound='left',state =  non_group_mode_state_unmark_all)
            c_local_add_separator()

            c_local_add_command(label = STR("Hide group"),             command = self.hide_group, image = self.ico_empty,compound='left',accelerator="F12")
            c_local_add_separator()


            nothing_tagged = not anything_tagged

            anything_tagged_state=('disabled','normal')[anything_tagged]
            anything_tagged_state_and_group=('disabled','normal')[anything_tagged and not self.operation_mode]
            nothing_tagged_state=('disabled','normal')[nothing_tagged]

            anything_tagged_state_win=('disabled','normal')[anything_tagged and windows ]
            anything_tagged_state_win_and_group=('disabled','normal')[anything_tagged and windows and not self.operation_mode]

            anything_not_tagged = any( {} )


            any_not_marked_state = ('disabled','normal')[any_not_marked]

            #nothing_tagged_state_local = ('disabled','normal')[no_mark_in_curr_group]

            anything_tagged_state_win_local=('disabled','normal')[any_mark_in_curr_group_state and windows ] if self.sel_group_id else 'disabled'
            anything_tagged_state_win_local_and_group=('disabled','normal')[any_mark_in_curr_group_state and windows and not self.operation_mode] if self.sel_group_id else 'disabled'

            c_local_add_command(label = STR('Remove Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(DELETE,0),accelerator="Delete",state=any_mark_in_curr_group_state, image = self.ico_empty,compound='left')
            c_local_entryconfig(27,foreground='red',activeforeground='red')
            c_local_add_command(label = STR('Softlink Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(SOFTLINK,0),accelerator="Insert",state=any_mark_in_curr_group_state_and_group, image = self.ico_empty,compound='left')
            c_local_entryconfig(28,foreground='red',activeforeground='red')
            c_local_add_command(label = STR('Create *.lnk for Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(WIN_LNK,0),accelerator="Alt+Shift+Insert",state=anything_tagged_state_win_local_and_group, image = self.ico_empty,compound='left')
            c_local_entryconfig(29,foreground='red',activeforeground='red')
            c_local_add_command(label = STR('Hardlink Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(HARDLINK,0),accelerator="Shift+Insert",state=any_mark_in_curr_group_state_and_group, image = self.ico_empty,compound='left')
            c_local_entryconfig(30,foreground='red',activeforeground='red')

            pop_add_cascade(label = STR('Local (this group)'),menu = c_local,state=item_actions_state, image = self.ico_empty,compound='left')
            pop_add_separator()

            c_all = Menu(pop,tearoff=0,bg=self.bg_color)

            c_all.add_command(label = STR("Mark all files"),        command = lambda : self.mark_on_all(self.set_mark),accelerator="Ctrl+A", image = self.ico_empty,compound='left',state = any_not_marked_state )
            c_all.add_command(label = STR("Unmark all files"),        command = lambda : self.mark_on_all(self.unset_mark),accelerator="Ctrl+N", image = self.ico_empty,compound='left',state = anything_tagged_state)
            c_all.add_separator()
            c_all.add_command(label = STR('Mark By expression') +' ...',command = lambda : self.mark_expression(self.set_mark,STR('Mark files'),True),accelerator="Ctrl+", image = self.ico_empty,compound='left',state = any_not_marked_state)
            c_all.add_command(label = STR('Unmark By expression') +' ...',command = lambda : self.mark_expression(self.unset_mark,STR('Unmark files'),True),accelerator="Ctrl-", image = self.ico_empty,compound='left',state = anything_tagged_state)
            c_all.add_separator()
            c_all.add_command(label = STR("Mark Oldest files"),     command = lambda : self.mark_all_by_ctime('oldest',self.set_mark),accelerator="Ctrl+O", image = self.ico_empty,compound='left',state = any_not_marked_state)
            c_all.add_command(label = STR("Unmark Oldest files"),     command = lambda : self.mark_all_by_ctime('oldest',self.unset_mark),accelerator="Ctrl+Shift+O", image = self.ico_empty,compound='left',state = anything_tagged_state)
            c_all.add_separator()
            c_all.add_command(label = STR("Mark Youngest files"),   command = lambda : self.mark_all_by_ctime('youngest',self.set_mark),accelerator="Ctrl+Y", image = self.ico_empty,compound='left',state = any_not_marked_state)
            c_all.add_command(label = STR("Unmark Youngest files"),   command = lambda : self.mark_all_by_ctime('youngest',self.unset_mark),accelerator="Ctrl+Shift+Y", image = self.ico_empty,compound='left',state = anything_tagged_state)
            c_all.add_separator()
            c_all.add_command(label = STR("Invert marks"),   command = lambda : self.mark_on_all(self.invert_mark),accelerator="Ctrl+I, *", image = self.ico_empty,compound='left')
            c_all.add_separator()

            mark_cascade_path = Menu(c_all, tearoff = 0,bg=self.bg_color)
            unmark_cascade_path = Menu(c_all, tearoff = 0,bg=self.bg_color)

            row=0
            for path in dude_core.scanned_paths:
                mark_cascade_path.add_command(image=self.icon_nr[row], label = path, compound = 'left', command  = lambda pathpar=path: self.action_on_path(pathpar,self.set_mark,True) ,accelerator="Ctrl+"+str(row+1) )
                unmark_cascade_path.add_command(image=self.icon_nr[row], label = path, compound = 'left',  command  = lambda pathpar=path: self.action_on_path(pathpar,self.unset_mark,True) ,accelerator="Ctrl+Shift+"+str(row+1))
                row+=1

            c_all.add_command(label = STR("Mark on specified directory ..."),   command = lambda : self.mark_subpath(self.set_mark,True), image = self.ico_empty,compound='left')
            c_all.add_command(label = STR("Unmark on specified directory ..."),   command = lambda : self.mark_subpath(self.unset_mark,True), image = self.ico_empty,compound='left',state = anything_tagged_state)
            c_all.add_separator()

            c_all.add_cascade(label = STR("Mark on scan path"),             menu = mark_cascade_path, image = self.ico_empty,compound='left')
            c_all.add_cascade(label = STR("Unmark on scan path"),             menu = unmark_cascade_path, image = self.ico_empty,compound='left',state = anything_tagged_state)
            c_all.add_separator()

            c_all.add_command(label = STR("Mark biggest files"),             command = lambda : self.mark_all_by_size(self.set_mark,True), image = self.ico_empty,compound='left',state = non_group_mode_state_mark_all)
            c_all.add_command(label = STR("Unmark biggest files"),             command = lambda : self.mark_all_by_size(self.unset_mark,True), image = self.ico_empty,compound='left',state =  non_group_mode_state_unmark_all)
            c_all.add_separator()

            c_all.add_command(label = STR("Mark smallest files"),             command = lambda : self.mark_all_by_size(self.set_mark,False), image = self.ico_empty,compound='left',state = non_group_mode_state_mark_all)
            c_all.add_command(label = STR("Unmark smallest files"),             command = lambda : self.mark_all_by_size(self.unset_mark,False), image = self.ico_empty,compound='left',state =  non_group_mode_state_unmark_all)
            c_all.add_separator()

            c_all.add_command(label = STR('Remove Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(DELETE,1),accelerator="Ctrl+Delete",state=anything_tagged_state, image = self.ico_empty,compound='left')
            c_all.entryconfig(27,foreground='red',activeforeground='red')
            c_all.add_command(label = STR('Softlink Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(SOFTLINK,1),accelerator="Ctrl+Insert",state=anything_tagged_state_and_group, image = self.ico_empty,compound='left')
            c_all.entryconfig(28,foreground='red',activeforeground='red')
            c_all.add_command(label = STR('Create *.lnk for Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(WIN_LNK,1),accelerator="Ctrl+Alt+Shift+Insert",state=anything_tagged_state_win_and_group, image = self.ico_empty,compound='left')
            c_all.entryconfig(29,foreground='red',activeforeground='red')
            c_all.add_command(label = STR('Hardlink Marked Files ...'),command=lambda : self.process_files_in_groups_wrapper(HARDLINK,1),accelerator="Ctrl+Shift+Insert",state=anything_tagged_state_and_group, image = self.ico_empty,compound='left')
            c_all.entryconfig(30,foreground='red',activeforeground='red')

            pop_add_cascade(label = STR('All Files'),menu = c_all,state=item_actions_state, image = self.ico_empty,compound='left')

            c_nav = Menu(self.menubar,tearoff=0,bg=self.bg_color)
            c_nav_add_command = c_nav.add_command
            c_nav_add_separator = c_nav.add_separator

            c_nav_add_command(label = STR('Go to dominant group (by size sum)'),command = lambda : self.goto_max_group(1), accelerator="F7", image = self.ico['dominant_size'],compound='left')
            c_nav_add_command(label = STR('Go to dominant group (by quantity)'),command = lambda : self.goto_max_group(0), accelerator="F8", image = self.ico['dominant_quant'],compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to next marked file')       ,command = lambda : self.goto_next_mark(self.groups_tree,1,0),accelerator="Right",state='normal', image = self.ico['next_marked'],compound='left')
            c_nav_add_command(label = STR('Go to previous marked file')   ,command = lambda : self.goto_next_mark(self.groups_tree,-1,0), accelerator="Left",state='normal', image = self.ico['prev_marked'],compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to next not marked file')       ,command = lambda : self.goto_next_mark(self.groups_tree,1,1),accelerator="Shift+Right",state='normal', image = self.ico['next_unmarked'],compound='left')
            c_nav_add_command(label = STR('Go to previous not marked file')   ,command = lambda : self.goto_next_mark(self.groups_tree,-1,1), accelerator="Shift+Left",state='normal', image = self.ico['prev_unmarked'],compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to parent directory')   ,command = self.go_to_parent_dir, accelerator="Backspace",state=parent_dir_state, image = self.ico_empty,compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to next group')       ,command = lambda : self.goto_next_prev_group(1),accelerator="Pg Down",state='normal', image = self.ico_empty,compound='left')
            c_nav_add_command(label = STR('Go to previous group')   ,command = lambda : self.goto_next_prev_group(-1), accelerator="Pg Up",state='normal', image = self.ico_empty,compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to first group')       ,command = lambda : self.goto_first_last_group(0),accelerator="Home",state='normal', image = self.ico_empty,compound='left')
            c_nav_add_command(label = STR('Go to last group')   ,command = lambda : self.goto_first_last_group(-1),accelerator="End",state='normal', image = self.ico_empty,compound='left')

        else:
            dir_actions_state=('disabled','normal')[self.sel_kind in (self.DIR,self.DIRLINK)]
            dir_actions_state_and_group=('disabled','normal')[self.sel_kind in (self.DIR,self.DIRLINK) and not self.operation_mode]
            dir_actions_state_win=('disabled','normal')[(self.sel_kind in (self.DIR,self.DIRLINK)) and windows]
            dir_actions_state_win_and_group=('disabled','normal')[(self.sel_kind in (self.DIR,self.DIRLINK)) and windows and not self.operation_mode]

            c_local = Menu(pop,tearoff=0,bg=self.bg_color)
            c_local_add_command = c_local.add_command
            c_local_add_separator = c_local.add_separator
            c_local_entryconfig = c_local.entryconfig

            duplicate_file_actions_state=('disabled',item_actions_state)[self.sel_kind==self.FILE]

            self_FILE=self.FILE

            self_current_folder_items=self.current_folder_items

            self_current_folder_items_dict = self.current_folder_items_dict

            markable_files_in_folder = any( { True for item in self_current_folder_items if self_current_folder_items_dict[item][1]==self_FILE } )
            markable_files_in_folder_state = ('disabled','normal')[markable_files_in_folder]

            c_local_add_command(label = STR("Toggle Mark"),  command = lambda : self.tag_toggle_selected(tree,self.sel_item),accelerator="space",state=duplicate_file_actions_state, image = self.ico_empty,compound='left')
            c_local_add_separator()
            c_local_add_command(label = STR("Mark all files"),        command = lambda : self.mark_in_folder(self.set_mark),accelerator="A",state=markable_files_in_folder_state, image = self.ico_empty,compound='left')
            c_local_add_command(label = STR("Unmark all files"),        command = lambda : self.mark_in_folder(self.unset_mark),accelerator="N",state=markable_files_in_folder_state, image = self.ico_empty,compound='left')
            c_local_add_separator()
            c_local_add_command(label = STR('Mark By expression') + ' ...',command = lambda : self.mark_expression(self.set_mark,STR('Mark files')),accelerator="+", image = self.ico_empty,compound='left',state = markable_files_in_folder_state)
            c_local_add_command(label = STR('Unmark By expression') +' ...',command = lambda : self.mark_expression(self.unset_mark,STR('Unmark files')),accelerator="-", image = self.ico_empty,compound='left', state = markable_files_in_folder_state)
            c_local_add_separator()

            anything_tagged_state=('disabled','normal')[bool(self.current_folder_items_tagged)]
            anything_tagged_state_and_group=('disabled','normal')[bool(self.current_folder_items_tagged) and not self.operation_mode]

            anything_tagged_state_win=('disabled','normal')[bool(self.current_folder_items_tagged) and windows]
            anything_tagged_state_win_and_group=('disabled','normal')[bool(self.current_folder_items_tagged) and windows and not self.operation_mode]

            c_local_add_command(label = STR('Remove Marked Files ...'),command=lambda : self.process_files_in_folder_wrapper(DELETE,0),accelerator="Delete",state=anything_tagged_state, image = self.ico_empty,compound='left')
            c_local_add_command(label = STR('Softlink Marked Files ...'),command=lambda : self.process_files_in_folder_wrapper(SOFTLINK,0),accelerator="Insert",state=anything_tagged_state_and_group, image = self.ico_empty,compound='left')
            c_local_add_command(label = STR('Create *.lnk for Marked Files ...'),command=lambda : self.process_files_in_folder_wrapper(WIN_LNK,0),accelerator="Alt+Shift+Insert",state=anything_tagged_state_win_and_group, image = self.ico_empty,compound='left')

            c_local_entryconfig(8,foreground='red',activeforeground='red')
            c_local_entryconfig(9,foreground='red',activeforeground='red')
            c_local_entryconfig(10,foreground='red',activeforeground='red')

            pop_add_cascade(label = STR('Local (this folder)'),menu = c_local,state=item_actions_state, image = self.ico_empty,compound='left')
            pop_add_separator()

            c_sel_sub = Menu(pop,tearoff=0,bg=self.bg_color)
            c_sel_sub_add_command = c_sel_sub.add_command
            c_sel_sub_add_command(label = STR("Mark All Duplicates in Subdirectory"),  command = lambda : self.sel_dir(self.set_mark),accelerator="D",state=dir_actions_state, image = self.ico_empty,compound='left')
            c_sel_sub_add_command(label = STR("Unmark All Duplicates in Subdirectory"),  command = lambda : self.sel_dir(self.unset_mark),accelerator="Shift+D",state=dir_actions_state, image = self.ico_empty,compound='left')
            c_sel_sub.add_separator()

            c_sel_sub_add_command(label = STR('Remove Marked Files in Subdirectory Tree ...'),command=lambda : self.process_files_in_folder_wrapper(DELETE,True),accelerator="Delete",state=dir_actions_state, image = self.ico_empty,compound='left')
            c_sel_sub_add_command(label = STR('Softlink Marked Files in Subdirectory Tree ...'),command=lambda : self.process_files_in_folder_wrapper(SOFTLINK,True),accelerator="Insert",state=dir_actions_state_and_group, image = self.ico_empty,compound='left')
            c_sel_sub_add_command(label = STR('Create *.lnk for Marked Files in Subdirectory Tree ...'),command=lambda : self.process_files_in_folder_wrapper(WIN_LNK,True),accelerator="Alt+Shift+Insert",state=dir_actions_state_win_and_group, image = self.ico_empty,compound='left')

            c_sel_sub.entryconfig(3,foreground='red',activeforeground='red')
            c_sel_sub.entryconfig(4,foreground='red',activeforeground='red')
            c_sel_sub.entryconfig(5,foreground='red',activeforeground='red')

            pop_add_cascade(label = STR('Selected Subdirectory'),menu = c_sel_sub,state=dir_actions_state, image = self.ico_empty,compound='left')

            c_nav = Menu(pop,tearoff=0,bg=self.bg_color)
            c_nav_add_command = c_nav.add_command
            c_nav_add_separator = c_nav.add_separator

            c_nav_add_command(label = STR('Go to dominant folder (by size sum)'),command = lambda : self.goto_max_folder(1),accelerator="F5", image = self.ico['dominant_size'],compound='left')
            c_nav_add_command(label = STR('Go to dominant folder (by quantity)'),command = lambda : self.goto_max_folder(0) ,accelerator="F6", image = self.ico['dominant_quant'],compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to next marked file')       ,command = lambda : self.goto_next_mark(self.folder_tree,1,0),accelerator="Right",state='normal', image = self.ico['next_marked'],compound='left')
            c_nav_add_command(label = STR('Go to previous marked file')   ,command = lambda : self.goto_next_mark(self.folder_tree,-1,0), accelerator="Left",state='normal', image = self.ico['prev_marked'],compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to next not marked file')       ,command = lambda : self.goto_next_mark(self.folder_tree,1,1),accelerator="Shift+Right",state='normal', image = self.ico['next_unmarked'],compound='left')
            c_nav_add_command(label = STR('Go to previous not marked file')   ,command = lambda : self.goto_next_mark(self.folder_tree,-1,1), accelerator="Shift+Left",state='normal', image = self.ico['prev_unmarked'],compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to parent directory')       ,command = self.go_to_parent_dir, accelerator="Backspace",state=parent_dir_state, image = self.ico_empty,compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to next duplicate')       ,command = lambda : self.goto_next_prev_duplicate_in_folder(1),accelerator="Pg Down",state='normal', image = self.ico_empty,compound='left')
            c_nav_add_command(label = STR('Go to previous duplicate')  ,command = lambda : self.goto_next_prev_duplicate_in_folder(-1), accelerator="Pg Up",state='normal', image = self.ico_empty,compound='left')
            c_nav_add_separator()
            c_nav_add_command(label = STR('Go to first entry')       ,command = lambda : self.goto_first_last_dir_entry(0),accelerator="Home",state='normal', image = self.ico_empty,compound='left')
            c_nav_add_command(label = STR('Go to last entry')   ,command = lambda : self.goto_first_last_dir_entry(-1), accelerator="End",state='normal', image = self.ico_empty,compound='left')

        pop_add_separator()
        pop_add_cascade(label = STR('Navigation'),menu = c_nav,state=item_actions_state, image = self.ico_empty,compound='left')

        pop_add_separator()
        pop_add_command(label = STR('Open File'),command = self.open_file,accelerator="Return",state=file_actions_state, image = self.ico_empty,compound='left')
        pop_add_command(label = STR('Open Folder(s)'),command = self.open_folder,accelerator="Alt+Return",state=file_or_dir_actions_state, image = self.ico_empty,compound='left')

        pop_add_separator()
        pop_add_command(label = STR('Scan') + ' ...',  command = self.scan_dialog_show,accelerator='S',image = self.ico['scan'],compound='left')
        pop_add_command(label = STR('Settings') + ' ...',  command = lambda : self.get_settings_dialog().show(),accelerator='F2',image = self.ico['settings'],compound='left')
        pop_add_separator()
        pop_add_command(label = STR('Show/Update Preview'),  command = self.show_preview, accelerator='F9',image = self.ico_empty,compound='left',state=('disabled','normal')[bool(not self.cfg_get_bool(CFG_KEY_PREVIEW_AUTO_UPDATE) or not self.preview_shown )])
        pop_add_command(label = STR('Hide Preview window'),  command = self.hide_preview, accelerator='F11',image = self.ico_empty,compound='left',state=('disabled','normal')[self.preview_shown])
        pop_add_separator()
        pop_add_command(label = STR('Copy full path'),command = self.clip_copy_full_path_with_file,accelerator='Ctrl+C',state = 'normal' if (self.sel_kind and self.sel_kind!=self.HASH_GROUP) else 'disabled', image = self.ico_empty,compound='left')
        #pop_add_command(label = 'Copy only path',command = self.clip_copy_full,accelerator="C",state = 'normal' if self.sel_item!=None else 'disabled')
        pop_add_separator()
        pop_add_command(label = STR('Find') + ' ...',command = self.finder_wrapper_show,accelerator="F",state = 'normal' if self.sel_item is not None else 'disabled', image = self.ico_empty,compound='left')
        pop_add_command(label = STR('Find next'),command = self.find_next,accelerator="F3",state = 'normal' if self.sel_item is not None else 'disabled', image = self.ico_empty,compound='left')
        pop_add_command(label = STR('Find prev'),command = self.find_prev,accelerator="Shift+F3",state = 'normal' if self.sel_item is not None else 'disabled', image = self.ico_empty,compound='left')
        pop_add_separator()

        pop_add_command(label = STR('Exit'),  command = self.exit ,image = self.ico['exit'],compound='left')

        try:
            self.hide_tooltip()

            self.menubar_unpost()
            #self.popup_groups_unpost()
            #self.popup_folder_unpost()

            pop.tk_popup(event.x_root, event.y_root)
        except Exception as e:
            print(e)

        pop.grab_release()

    @logwrapper
    def empty_folder_remove_ask(self):
        initialdir = self.last_dir if self.last_dir else self.cwd
        if res:=askdirectory(title=STR('Select Directory'),initialdir=initialdir,parent=self.main):
            self.last_dir=res
            final_info = self.empty_dirs_removal(res,True)

            self.get_text_info_dialog().show(STR('Removed empty directories'),'\n'.join(final_info))
            self.store_text_dialog_fields(self.text_info_dialog)

            self.tree_folder_update(self.sel_path_full)

    @logwrapper
    def sel_dir(self,action):
        self.action_on_path(self.sel_full_path_to_file,action,True)

    @logwrapper
    def column_sort_click(self, tree, colname):
        prev_colname,prev_sort_index,prev_is_numeric,prev_reverse,prev_updir_code,prev_dir_code,prev_non_dir_code=self.column_sort_last_params[tree]
        reverse = not prev_reverse if colname == prev_colname else prev_reverse
        tree.heading(prev_colname, text=self.org_label[prev_colname])

        updir_code,dir_code,non_dir_code = (2,1,0) if reverse else (0,1,2)

        sort_index=self.REAL_SORT_COLUMN_INDEX[colname]
        is_numeric=self.REAL_SORT_COLUMN_IS_NUMERIC[colname]
        self.column_sort_last_params[tree]=(colname,sort_index,is_numeric,reverse,updir_code,dir_code,non_dir_code)

        self.column_sort(tree)

    @logwrapper
    def tree_sort_item(self,tree,parent_item,lower_tree):
        colname,sort_index,is_numeric,reverse,updir_code,dir_code,non_dir_code = self.column_sort_last_params[tree]

        real_column_to_sort=self.REAL_SORT_COLUMN[colname]

        tlist=[]
        tree_set = tree.set
        tlist_append = tlist.append
        self_UPDIR = self.UPDIR
        dir_or_dirlink = (self.DIR,self.DIRLINK)

        for item in (self.tree_children_sub[parent_item] if parent_item else self.tree_children[tree]):
            sortval_org=tree_set(item,real_column_to_sort)
            sortval=(int(sortval_org) if sortval_org.isdigit() else 0) if is_numeric else sortval_org

            if lower_tree:
                kind = tree_set(item,'kind')
                code=updir_code if kind==self_UPDIR else dir_code if kind in dir_or_dirlink else non_dir_code
                tlist_append( ( (code,sortval),item) )
            else:
                tlist_append( (sortval,item) )

        tlist.sort(reverse=reverse,key=lambda x: x[0])

        if not parent_item:
            parent_item=''

        tree_move = tree.move
        _ = {tree_move(item, parent_item, index) for index,(val_tuple,item) in enumerate(sorted(tlist,reverse=reverse,key=lambda x: x[0]) ) }

        if lower_tree:
            self.current_folder_items = self.tree_children[self.folder_tree]

    @restore_status_line
    @block_and_log
    def column_sort(self, tree):
        self.status(STR('Sorting...'))
        colname,sort_index,is_numeric,reverse,updir_code,dir_code,non_dir_code = self.column_sort_last_params[tree]

        self.column_sort_set_arrow(tree)

        self_tree_sort_item = self.tree_sort_item

        if tree==self.groups_tree:
            if colname in ('path','file','ctime_h') or (self.operation_mode and colname=='size_h'):
                for group_id in self.tree_children[tree]:
                    self_tree_sort_item(tree,group_id,False)
            else:
                self_tree_sort_item(tree,None,False)
        else:
            self_tree_sort_item(tree,None,True)

        tree.update()
        self.create_my_prev_next_dicts(tree)

    def column_sort_set_arrow(self, tree):
        colname,sort_index,is_numeric,reverse,updir_code,dir_code,non_dir_code = self.column_sort_last_params[tree]
        tree.heading(colname, text=self.org_label[colname] + ' ' + str('\u25BC' if reverse else '\u25B2') )

    @logwrapper
    def get_closest_in_folder(self,prev_list,item,item_name,new_list):
        if item in new_list:
            return item

        if not new_list:
            return None

        self_current_folder_items_dict = self.current_folder_items_dict

        new_list_names=[self_current_folder_items_dict[item][0] for item in self.current_folder_items] if self.current_folder_items else []

        if item_name in new_list_names:
            return new_list[new_list_names.index(item_name)]

        if item in prev_list:
            org_index=prev_list.index(item)

            new_list_len=len(new_list)
            for i in range(new_list_len):
                if (index_m_i:=org_index-i) >=0:
                    nearest = prev_list[index_m_i]
                    if nearest in new_list:
                        return nearest
                elif (index_p_i:=org_index+i) < new_list_len:
                    nearest = prev_list[index_p_i]
                    if nearest in new_list:
                        return nearest
                else:
                    return None

        return None

    @logwrapper
    def get_closest_in_groups(self,prev_list,item,new_list):
        if item in new_list:
            return item

        if not new_list:
            return None

        if item in prev_list:
            sel_index=prev_list.index(item)

            new_list_len=len(new_list)
            for i in range(new_list_len):
                if (index_m_i:=sel_index-i) >=0:
                    nearest = prev_list[index_m_i]
                    if nearest in new_list:
                        try:
                            return self.groups_tree.get_children(nearest)[-1]
                        except:
                            pass

                        return nearest

                elif (index_p_i:=sel_index+i) < new_list_len:
                    nearest = prev_list[index_p_i]
                    if nearest in new_list:
                        try:
                            return self.groups_tree.get_children(nearest)[0]
                        except:
                            pass

                        return nearest
                else:
                    return None

        return None


def bind_app_globals(namespace):
    globals().update(namespace)
