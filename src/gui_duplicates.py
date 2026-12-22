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

from gui_decorators import block, block_and_log, catched, logwrapper, restore_status_line

class GuiDuplicatesMixin:
    def set_dev_to_scan_menu(self):
        self.drives_menu.delete(0,'end')

        if not windows:
            try:
                labes_dict = get_dev_labes_dict()
            except Exception as lsblk_ex:
                print(lsblk_ex)

        for part in disk_partitions(all=False):
            filesystem_label=None

            if windows:
                if 'cdrom' in part.opts or part.fstype == '':
                    # skip cd-rom drives with no disk in it; they may raise
                    # ENOENT, pop-up a Windows GUI error for a non-ready
                    # partition or just hang.
                    continue

                try:
                    filesystem_label = GetVolumeInformation(part.mountpoint)[0]
                except Exception as lab_ex:
                    print(lab_ex)
            else:
                try:
                    filesystem_label = labes_dict[part.mountpoint]
                except Exception as lab_ex:
                    print(lab_ex)

            if part.fstype != 'squashfs':
                self.drives_menu.add_command(label=f'{part.mountpoint} ({filesystem_label})' if filesystem_label else part.mountpoint,command = lambda dev=part.mountpoint,label=filesystem_label : self.path_to_scan_add(normpath(abspath(dev))) )

    def set_rec_to_scan_menu(self):
        self.recents_menu.delete(0,'end')

        for path in self.cfg.get(CFG_RECENTS).split('|')[0:16]:
            if path:
                self.recents_menu.add_command(label=path,command = lambda path=path : self.path_to_scan_add(path) )

    def path_to_scan_add(self,path):
        if len(self.paths_to_scan_from_dialog)<self.MAX_PATHS:
            self.paths_to_scan_from_dialog.append(path)
            self.paths_to_scan_update()
        else:
            l_error('can\'t add:%s. limit exceeded',path)

    def scan_wrapper(self):
        if self.scanning_in_progress:
            l_warning('scan_wrapper collision')
            return

        self.scanning_in_progress=True

        try:
            if self.scan():
                self.scan_dialog_hide_wrapper()
        except Exception as e:
            l_error(e)
            self.status(str(e))

        self.scanning_in_progress=False

    def scan_dialog_hide_wrapper(self):
        self.scan_dialog.hide()
        self.groups_tree.focus_set()

    def scan_update_info_path_nr(self):
        self.update_scan_path_nr=True

    def status_progress(self,text=''):
        if text != self.prev_status_progress_text:
            self.progress_dialog_on_scan.lab[1].configure(text=text)
            self.progress_dialog_on_scan.area_main.update()
            self.prev_status_progress_text=text

    @restore_status_line
    @logwrapper
    def scan(self):
        self.status_mode.configure(text='')
        from threading import Thread

        self.status(STR('Scanning') + '...')
        self.cfg.set_bool(CFG_KEY_include_hidden,self.scan_hidden_var.get())
        self.cfg.set_bool(CFG_KEY_LOG_SKIPPED,self.log_skipped_files_var.get())
        self.cfg.write()

        self.hide_preview(False)
        dude_core.reset()
        self.status_path_configure(text='')
        self.groups_show()

        paths_to_scan_from_entry = [var.get() for var in self.paths_to_scan_entry_var.values() if bool(var.get())]
        exclude_from_entry = [var.get() for var in self.exclude_entry_var.values()]

        if res:=dude_core.set_exclude_masks(self.cfg_get_bool(CFG_KEY_EXCLUDE_REGEXP),exclude_from_entry):
            self.get_info_dialog_on_scan().show('Error. Fix expression.',res)
            return False
        self.cfg.set(CFG_KEY_EXCLUDE,'|'.join(exclude_from_entry))

        if not paths_to_scan_from_entry:
            self.get_info_dialog_on_scan().show('Error. No paths to scan.','Add paths to scan.')
            return False

        if res:=dude_core.set_paths_to_scan(paths_to_scan_from_entry):
            self.get_info_dialog_on_scan().show('Error. Fix paths selection.',res)
            return False

        recents=set(self.cfg.get(CFG_RECENTS).split('|'))
        recents.update(paths_to_scan_from_entry)

        self.cfg.set(CFG_RECENTS,'|'.join(sorted(list(recents))))

        dude_core.scan_update_info_path_nr=self.scan_update_info_path_nr

        self.main_update()

        #############################
        self_progress_dialog_on_scan = self.get_progress_dialog_on_scan()
        self_progress_dialog_on_scan_lab = self_progress_dialog_on_scan.lab
        self_progress_dialog_on_scan_area_main_update = self_progress_dialog_on_scan.area_main.update

        self_progress_dialog_on_scan_progr1var = self_progress_dialog_on_scan.progr1var
        self_progress_dialog_on_scan_progr2var = self_progress_dialog_on_scan.progr2var

        self_progress_dialog_on_scan_lab_r1_config = self_progress_dialog_on_scan.lab_r1.config
        self_progress_dialog_on_scan_lab_r2_config = self_progress_dialog_on_scan.lab_r2.config

        str_self_progress_dialog_on_scan_abort_button = str(self_progress_dialog_on_scan.abort_button)
        #############################

        self.scan_dialog.widget.update()
        self.tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('If you abort at this stage,\nyou will not get any results.')
        self_progress_dialog_on_scan.abort_button.configure(image=self.ico['cancel'],text=STR('Cancel'),compound='left')
        self_progress_dialog_on_scan.abort_button.pack(side='bottom', anchor='n',padx=5,pady=5)

        self.action_abort=False
        self_progress_dialog_on_scan.abort_button.configure(state='normal')

        self.update_scan_path_nr=False

        dude_core.log_skipped = self.log_skipped_files_var.get()

        self.operation_mode = operation_mode = self.operation_mode_var.get()

        image_min_size_int = -1
        if self.image_min_size_check_var.get():
            if image_min_size := self.image_min_size_var.get():
                try:
                    image_min_size_int = int(image_min_size)
                except Exception as e:
                    self.get_info_dialog_on_scan().show('Image Min size value error',STR('fix:') + f' "{image_min_size}"')
                    return

                if image_min_size_int<0:
                    self.get_info_dialog_on_scan().show('Image Min size value error',STR('fix:') + f' "{image_min_size}"')
                    return

        image_max_size_int = -1
        if self.image_max_size_check_var.get():
            if image_max_size := self.image_max_size_var.get():
                try:
                    image_max_size_int = int(image_max_size)
                except Exception as e:
                    self.get_info_dialog_on_scan().show('Image Max size value error',STR('fix:') + f' "{image_max_size}"')
                    return

                if image_max_size_int<0:
                    self.get_info_dialog_on_scan().show('Image Max size value error',STR('fix:') + f' "{image_max_size}"')
                    return

        if image_min_size_int!=-1 and image_max_size_int!=-1 and image_min_size_int>image_max_size_int:
            self.get_info_dialog_on_scan().show('Image Min size > Image Max size error','Fix values')
            return

        if image_min_size_int==-1:
            image_min_size_int=0

        if image_max_size_int==-1:
            image_max_size_int=0

        ##################
        file_min_size_int = -1
        if self.file_min_size_check_var.get():
            if file_min_size := self.file_min_size_var.get():
                file_min_size_int = str_to_bytes(file_min_size)

                if file_min_size_int==-1:
                    self.get_info_dialog_on_scan().show('File Min size value error',STR('fix:') + f' "{file_min_size}"')
                    return

        file_max_size_int = -1
        if self.file_max_size_check_var.get():
            if file_max_size := self.file_max_size_var.get():
                file_max_size_int = str_to_bytes(file_max_size)

                if file_max_size_int==-1:
                    self.get_info_dialog_on_scan().show('File Max size value error',STR('fix:') + f' "{file_max_size}"')
                    return

        if file_min_size_int!=-1 and file_max_size_int!=-1 and file_min_size_int>file_max_size_int:
            self.get_info_dialog_on_scan().show('File Min size > File Max size error','Fix values')
            return

        if file_min_size_int==-1:
            file_min_size_int=0

        if file_max_size_int==-1:
            file_max_size_int=0

        #################
        include_hidden = self.scan_hidden_var.get()

        #################

        scan_thread=Thread(target=lambda : dude_core.scan(operation_mode,file_min_size_int,file_max_size_int,include_hidden),daemon=True)
        scan_thread.start()

        self_progress_dialog_on_scan.lab_l1.configure(text=STR('Total space:'))
        self_progress_dialog_on_scan.lab_l2.configure(text=STR('Files number:'))

        self_progress_dialog_on_scan_progr1var.set(0)
        self_progress_dialog_on_scan_progr2var.set(0)

        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            self_progress_dialog_on_scan.show(STR('Scanning for images'))
        else:
            self_progress_dialog_on_scan.show(STR('Scanning'))

        update_once=True

        prev_data={}
        new_data={}
        prev_path_nr=-1
        for i in range(1,5):
            prev_data[i]=''
            new_data[i]=''

        time_without_busy_sign=0

        self_progress_dialog_on_scan_progr1var.set(0)
        self_progress_dialog_on_scan_lab_r1_config(text='- - - -')
        self_progress_dialog_on_scan_progr2var.set(0)
        self_progress_dialog_on_scan_lab_r2_config(text='- - - -')

        wait_var=BooleanVar()
        wait_var.set(False)

        self_progress_dialog_on_scan_lab[2].configure(image='',text='')

        self_icon_nr = self.icon_nr
        self_tooltip_message = self.tooltip_message
        self_configure_tooltip = self.configure_tooltip

        scan_thread_is_alive = scan_thread.is_alive

        self_get_hg_ico = self.get_hg_ico

        local_bytes_to_str = bytes_to_str

        self_main_after = self.main.after
        self_main_wait_variable = self.main.wait_variable
        wait_var_set = wait_var.set
        wait_var_get = wait_var.get

        while scan_thread_is_alive():
            new_data[3]=local_bytes_to_str(dude_core.info_size_sum)
            new_data[4]=fnumber(dude_core.info_counter)

            anything_changed=False
            for i in (3,4):
                if new_data[i] != prev_data[i]:
                    prev_data[i]=new_data[i]
                    self_progress_dialog_on_scan_lab[i].configure(text=new_data[i])
                    anything_changed=True

            now=time()
            if self.update_scan_path_nr:
                self.update_scan_path_nr=False
                self_progress_dialog_on_scan_lab[0].configure(image=self_icon_nr[dude_core.info_path_nr])
                self_progress_dialog_on_scan_lab[1].configure(text=dude_core.info_path_to_scan)

            if anything_changed:
                time_without_busy_sign=now

                if operation_mode in (MODE_SIMILARITY,MODE_GPS):
                    self_progress_dialog_on_scan_lab_r1_config(text=local_bytes_to_str(dude_core.info_size_sum_images))
                    self_progress_dialog_on_scan_lab_r2_config(text=fnumber(dude_core.info_counter_images))

                if update_once:
                    update_once=False
                    self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('If you abort at this stage,\nyou will not get any results.')
                    self_configure_tooltip(str_self_progress_dialog_on_scan_abort_button)

                    self_progress_dialog_on_scan_lab[2].configure(image=self.ico_empty)
            else :
                if now>time_without_busy_sign+1.0:
                    self_progress_dialog_on_scan_lab[2].configure(image=self_get_hg_ico(),text = '', compound='left')

                    self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]='currently scanning:\n%s...' % dude_core.info_line
                    self_configure_tooltip(str_self_progress_dialog_on_scan_abort_button)
                    update_once=True

            self_progress_dialog_on_scan_area_main_update()

            if self.action_abort:
                dude_core.abort()
                break

            self_main_after(100,lambda : wait_var_set(not wait_var_get()))
            self_main_wait_variable(wait_var)

        scan_thread.join()

        if self.action_abort:
            self_progress_dialog_on_scan.hide(True)
            return False

        #############################
        if dude_core.sum_size==0:
            self_progress_dialog_on_scan.hide(True)
            self.get_info_dialog_on_scan().show(STR('Cannot Proceed.'),STR('No Duplicates.'))
            return False
        #############################

        self_status=self.status=self.status_progress

        self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('TOOLTIP_ABORT')
        self_progress_dialog_on_scan.abort_button.configure(image=self.ico['abort'],text=STR('Abort'),compound='left')

        self_progress_dialog_on_scan_progr1var_set = self_progress_dialog_on_scan_progr1var.set
        self_progress_dialog_on_scan_progr2var_set = self_progress_dialog_on_scan_progr2var.set

        prev_progress_size=0
        prev_progress_quant=0

        self_get_hg_ico = self.get_hg_ico

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            self_progress_dialog_on_scan_lab[0].configure(image=self.ico_empty,text='')
            self_progress_dialog_on_scan_lab[1].configure(image='',text='')
            self_progress_dialog_on_scan_lab[2].configure(image='',text='')
            self_progress_dialog_on_scan_lab[3].configure(image='',text='')
            self_progress_dialog_on_scan_lab[4].configure(image='',text='')


            self_progress_dialog_on_scan.widget.title(STR('Images hashing') if operation_mode == MODE_SIMILARITY else STR('GPS data extraction') )

            self_status(STR('Starting Images hashing ...'))

            hash_size = self.similarity_hsize_varx2.get()
            all_rotations = self.all_rotations.get()

            ih_thread=Thread(target=lambda : dude_core.images_processing(operation_mode,hash_size,all_rotations,image_min_size_int,image_max_size_int) ,daemon=True)
            ih_thread.start()

            ih_thread_is_alive = ih_thread.is_alive

            bytes_to_str_dude_core_sum_size = local_bytes_to_str(dude_core.info_size_sum_images)
            fnumber_dude_core_info_counter_images = fnumber(dude_core.info_counter_images)

            aborted=False

            while ih_thread_is_alive():
                anything_changed=False

                size_progress_info=dude_core.info_size_done_perc
                if size_progress_info!=prev_progress_size:
                    prev_progress_size=size_progress_info

                    self_progress_dialog_on_scan_progr1var_set(size_progress_info)
                    self_progress_dialog_on_scan_lab_r1_config(text='%s / %s' % (local_bytes_to_str(dude_core.info_size_done),bytes_to_str_dude_core_sum_size))
                    anything_changed=True

                quant_progress_info=dude_core.info_files_done_perc
                if quant_progress_info!=prev_progress_quant:
                    prev_progress_quant=quant_progress_info

                    self_progress_dialog_on_scan_progr2var_set(quant_progress_info)
                    self_progress_dialog_on_scan_lab_r2_config(text='%s / %s' % (fnumber(dude_core.info_files_done),fnumber_dude_core_info_counter_images))
                    anything_changed=True

                    self_progress_dialog_on_scan_area_main_update()

                if dude_core.can_abort and self.action_abort and not dude_core.abort_action:
                    dude_core.abort_action = True
                    self_progress_dialog_on_scan_lab[3].configure(image='',text=STR('Aborted'))
                    self_progress_dialog_on_scan.abort_button.configure(state='disabled',text='',image='')

                #if anything_changed:
                #    self_progress_dialog_on_scan_area_main_update = self_progress_dialog_on_scan.area_main.update

                self_progress_dialog_on_scan_lab[0].configure(image=self_get_hg_ico(),text='')

                self_status(dude_core.info)

                self_main_after(50,lambda : wait_var_set(not wait_var_get()))
                self_main_wait_variable(wait_var)

            ih_thread.join()

            self_progress_dialog_on_scan_progr1var_set(100)
            self_progress_dialog_on_scan_progr2var_set(100)

            self_progress_dialog_on_scan_lab_r1_config(text='-')
            self_progress_dialog_on_scan_lab_r2_config(text='-')

            self_progress_dialog_on_scan.widget.title(STR('Data clustering'))
            self_progress_dialog_on_scan.abort_button.configure(state='disabled',text='',image='')

            ####################################################
            self_progress_dialog_on_scan_lab[0].configure(image=self.ico_empty,text='')
            self_progress_dialog_on_scan_lab[1].configure(text=STR('... Clustering data ...'))
            self_progress_dialog_on_scan_lab[2].configure(text='')
            self_progress_dialog_on_scan_lab[3].configure(text='')
            self_progress_dialog_on_scan_lab[4].configure(text='')
            ####################################################

            if operation_mode==MODE_SIMILARITY:
                #clustering
                self_status(STR('Data clustering') + ' ...')

                distance = self.similarity_distance_var.get()

                sc_thread=Thread(target=lambda : dude_core.similarity_clustering(hash_size,distance,all_rotations),daemon=True)
                sc_thread.start()

                sc_thread_is_alive = sc_thread.is_alive

                while sc_thread_is_alive():
                    self_progress_dialog_on_scan_lab[0].configure(image=self_get_hg_ico(),text='')

                    self_progress_dialog_on_scan_lab[1].configure(image='',text=dude_core.info_line)

                    self_main_after(50,lambda : wait_var_set(not wait_var_get()))
                    self_main_wait_variable(wait_var)

                sc_thread.join()

            else:
                #gps clustering
                self_status(STR('Data clustering') + ' ...')

                distance = self.similarity_distance_var.get()

                gpsc_thread=Thread(target=lambda : dude_core.gps_clustering(distance),daemon=True)
                gpsc_thread.start()

                gpsc_thread_is_alive = gpsc_thread.is_alive

                while gpsc_thread_is_alive():
                    self_progress_dialog_on_scan_lab[0].configure(image=self_get_hg_ico(),text='')

                    self_progress_dialog_on_scan_lab[1].configure(image='',text=dude_core.info_line)

                    self_main_after(50,lambda : wait_var_set(not wait_var_get()))
                    self_main_wait_variable(wait_var)

                gpsc_thread.join()

            self_progress_dialog_on_scan.widget.config(cursor="watch")

            if not self.action_abort:
                self_progress_dialog_on_scan_lab[0].configure(image=self.ico_empty,text=STR('Finished.'))
                self_progress_dialog_on_scan_lab[1].configure(image='',text=STR('... Rendering data ...'))
                self_progress_dialog_on_scan_lab[2].configure(image='',text='')
                self_progress_dialog_on_scan_lab[3].configure(image='',text='')
                self_progress_dialog_on_scan_lab[4].configure(image='',text='')
                self_progress_dialog_on_scan_area_main_update()

            #############################

            #self_progress_dialog_on_scan.label.configure(text='\n\nrendering data ...\n')
            self_progress_dialog_on_scan.abort_button.pack_forget()
            self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=''
            self_progress_dialog_on_scan.widget.update()
            self.main.focus_set()

        else:
            self_status(STR('Calculating file hash') + ' ...')

            self_progress_dialog_on_scan.widget.title(STR('Calculating file hash'))

            self_status(STR('Starting file hash threads') + ' ...')
            hash_thread=Thread(target=dude_core.file_hash_calc,daemon=True)
            hash_thread.start()

            update_once=True
            self_progress_dialog_on_scan_lab[0].configure(image=self.ico_empty,text='')
            self_progress_dialog_on_scan_lab[1].configure(image='',text='')
            self_progress_dialog_on_scan_lab[2].configure(image='',text='')
            self_progress_dialog_on_scan_lab[3].configure(image='',text='')
            self_progress_dialog_on_scan_lab[4].configure(image='',text='')

            hash_thread_is_alive = hash_thread.is_alive

            bytes_to_str_dude_core_sum_size = local_bytes_to_str(dude_core.sum_size)

            self_main_after = self.main.after
            wait_var_get = wait_var.get
            wait_var_set = wait_var.set
            self_main_wait_variable = self.main.wait_variable

            #fnumber_dude_core_info_total = fnumber(dude_core.info_total)
            while hash_thread_is_alive():
                anything_changed=False

                size_progress_info=dude_core.info_size_done_perc
                if size_progress_info!=prev_progress_size:
                    prev_progress_size=size_progress_info

                    self_progress_dialog_on_scan_progr1var_set(size_progress_info)
                    self_progress_dialog_on_scan_lab_r1_config(text='%s / %s' % (local_bytes_to_str(dude_core.info_size_done),bytes_to_str_dude_core_sum_size))
                    anything_changed=True

                quant_progress_info=dude_core.info_files_done_perc
                if quant_progress_info!=prev_progress_quant:
                    prev_progress_quant=quant_progress_info

                    self_progress_dialog_on_scan_progr2var_set(quant_progress_info)
                    self_progress_dialog_on_scan_lab_r2_config(text='%s / %s' % (fnumber(dude_core.info_files_done),fnumber(dude_core.info_total)))
                    anything_changed=True

                if anything_changed:
                    if dude_core.info_found_groups:
                        #new_data[1]='Results'
                        new_data[2]='groups: %s' % fnumber(dude_core.info_found_groups)
                        new_data[3]='space: %s' % local_bytes_to_str(dude_core.info_found_dupe_space)
                        new_data[4]='folders: %s' % fnumber(dude_core.info_found_folders)

                        for i in (2,3,4):
                            if new_data[i] != prev_data[i]:
                                prev_data[i]=new_data[i]
                                self_progress_dialog_on_scan_lab[i].configure(text=new_data[i])

                    self_progress_dialog_on_scan_area_main_update()

                now=time()
                if anything_changed:
                    time_without_busy_sign=now
                    #info_line = dude_core.info_line if len(dude_core.info_line)<48 else ('...%s' % dude_core.info_line[-48:])
                    #self_progress_dialog_on_scan_lab[1].configure(text=info_line)

                    if update_once:
                        update_once=False
                        self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]='If you abort at this stage,\npartial results may be available\n(if any groups are found).'
                        self_configure_tooltip(str_self_progress_dialog_on_scan_abort_button)

                        self_progress_dialog_on_scan_lab[0].configure(image=self.ico_empty)
                else :
                    if now>time_without_busy_sign+1.0:
                        self_progress_dialog_on_scan_lab[0].configure(image=self_get_hg_ico(),text='')

                        self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('Calculating file hash') + ':\n%s...' % dude_core.info_line
                        self_configure_tooltip(str_self_progress_dialog_on_scan_abort_button)
                        update_once=True

                if dude_core.can_abort:
                    if self.action_abort:
                        self_progress_dialog_on_scan_lab[0].configure(image='',text=STR('Aborted.'))
                        self_progress_dialog_on_scan_lab[1].configure(text=STR('... Rendering data ...'))
                        self_progress_dialog_on_scan_lab[2].configure(text='')
                        self_progress_dialog_on_scan_lab[3].configure(text='')
                        self_progress_dialog_on_scan_lab[4].configure(text='')
                        self_progress_dialog_on_scan_area_main_update()
                        dude_core.abort()
                        break

                self_status(dude_core.info)

                self_main_after(100,lambda : wait_var_set(not wait_var_get()))
                self_main_wait_variable(wait_var)

            self_progress_dialog_on_scan.widget.config(cursor="watch")

            if not self.action_abort:
                self_progress_dialog_on_scan_lab[0].configure(image='',text=STR('Finished.'))
                self_progress_dialog_on_scan_lab[1].configure(image='',text=STR('... Rendering data ...'))
                self_progress_dialog_on_scan_lab[2].configure(image='',text='')
                self_progress_dialog_on_scan_lab[3].configure(image='',text='')
                self_progress_dialog_on_scan_lab[4].configure(image='',text='')
                self_progress_dialog_on_scan_area_main_update()

            #self_status('Finishing group Thread...')
            #############################

            #self_progress_dialog_on_scan.label.configure(text='\n\nrendering data ...\n')
            self_progress_dialog_on_scan.abort_button.configure(state='disabled',text='',image='')
            self_progress_dialog_on_scan.abort_button.pack_forget()
            self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=''
            self_progress_dialog_on_scan.widget.update()
            self.main.focus_set()

            hash_thread.join()

        self.groups_show()

        self_progress_dialog_on_scan.widget.config(cursor="")
        self_progress_dialog_on_scan.hide(True)
        self.status=self.status_main_win if windows else self.status_main

        if self.action_abort:
            self.get_info_dialog_on_scan().show(STR('ABORT_INFO'),STR('ABORT_INFO_FULL'))

        if self.cfg.get_bool(CFG_KEY_SHOW_PREVIEW):
            self.show_preview(False)

        return True

    def scan_dialog_show(self,do_scan=False):
        self.exclude_mask_update()
        self.paths_to_scan_update()
        self.scan_hidden_var.set(self.cfg_get_bool(CFG_KEY_include_hidden))
        self.log_skipped_files_var.set(self.cfg_get_bool(CFG_KEY_LOG_SKIPPED))

        self.scan_dialog.do_command_after_show=self.scan if do_scan else None

        self.scan_dialog.show()

        if dude_core.scanned_paths:
            self.paths_to_scan_from_dialog=dude_core.scanned_paths.copy()

    def paths_to_scan_update(self) :
        self_paths_to_scan_entry_var = self.paths_to_scan_entry_var
        self_paths_to_scan_frames = self.paths_to_scan_frames

        row=0
        for path in self.paths_to_scan_from_dialog:
            self_paths_to_scan_entry_var[row].set(path)
            self_paths_to_scan_frames[row].grid(row=row,column=0,sticky='news',columnspan=3)
            row+=1

        while row<self.MAX_PATHS:
            self_paths_to_scan_entry_var[row].set('')
            self_paths_to_scan_frames[row].grid_remove()
            row+=1

        if len(self.paths_to_scan_from_dialog)==self.MAX_PATHS:
            self.add_path_button.configure(state='disabled',text='')
        else:
            self.add_path_button.configure(state='normal',text=STR('Add path ...'))

    def exclude_regexp_set(self):
        self.cfg.set_bool(CFG_KEY_EXCLUDE_REGEXP,self.exclude_regexp_scan.get())

    def exclude_mask_update(self) :
        entries=[entry for entry in self.cfg_get(CFG_KEY_EXCLUDE,'').split('|') if entry]
        self_ico_delete = self.ico['delete']

        while len(self.exclude_frames)>len(entries):
            row=len(self.exclude_frames)-1
            self.exclude_frames.pop().destroy()
            del self.exclude_entry_var[row]
            del self.exclude_remove_buttons[row]

        for row,entry in enumerate(entries):
            if row==len(self.exclude_frames):
                frame=Frame(self.exclude_frame,bg=self.bg_color)
                self.exclude_frames.append(frame)
                self.exclude_entry_var[row]=StringVar(value=entry)
                Entry(
                    frame,
                    textvariable=self.exclude_entry_var[row],
                ).pack(side='left',expand=1,fill='both',pady=1,padx=(2,0))

                remove_expression_button=Button(
                    frame,
                    image=self_ico_delete,
                    command=lambda entrypar=entry: self.exclude_mask_remove(entrypar),
                    width=3,
                )
                remove_expression_button.pack(side='right',padx=2,pady=1,fill='y')
                self.exclude_remove_buttons[row]=remove_expression_button
                self.widget_tooltip(remove_expression_button,STR('Remove expression from list.'))
                self.exclude_frames[row].grid(
                    row=row,column=0,sticky='news',columnspan=3
                )
            else:
                if self.exclude_entry_var[row].get()!=entry:
                    self.exclude_entry_var[row].set(entry)
                    self.exclude_remove_buttons[row].configure(
                        command=lambda entrypar=entry: self.exclude_mask_remove(entrypar)
                    )

    def path_to_scan_add_dialog(self):
        initialdir = self.last_dir if self.last_dir else self.cwd
        if res:=askdirectory(title=STR('Select Directory'),initialdir=initialdir,parent=self.scan_dialog.area_main):
            self.last_dir=res
            self.path_to_scan_add(normpath(abspath(res)))

    def exclude_mask_add_dir(self):
        initialdir = self.last_dir if self.last_dir else self.cwd
        if res:=askdirectory(title=STR('Select Directory'),initialdir=initialdir,parent=self.scan_dialog.area_main):
            self.last_dir=res
            expr = normpath(abspath(res)) + (".*" if self.exclude_regexp_scan.get() else "*")
            self.exclude_mask_string(expr)

    def exclude_mask_add_dialog(self):
        self.get_exclude_dialog_on_scan().show(STR('Specify Exclude expression'),STR('expression:'),'')
        confirmed=self.exclude_dialog_on_scan.res_bool
        mask=self.exclude_dialog_on_scan.res_str

        if confirmed:
            self.exclude_mask_string(mask)

    def exclude_mask_string(self,mask):
        orglist=self.cfg_get(CFG_KEY_EXCLUDE,'').split('|')
        orglist.append(mask)
        self.cfg.set(CFG_KEY_EXCLUDE,'|'.join(orglist))
        self.exclude_mask_update()

    def path_to_scan_remove(self,row) :
        del self.paths_to_scan_from_dialog[row]
        self.paths_to_scan_update()

    def exclude_mask_remove(self,mask) :
        orglist=self.cfg_get(CFG_KEY_EXCLUDE,'').split('|')
        orglist.remove(mask)
        if '' in orglist:
            orglist.remove('')
        self.cfg.set(CFG_KEY_EXCLUDE,'|'.join(orglist))
        self.exclude_mask_update()

    @logwrapper
    def file_remove_callback_schedule(self,size,group_id,index_tuple):
        self.file_remove_callback_deque_append( (size,group_id,index_tuple) )

    @logwrapper
    def file_remove_callback(self,size,group_id,index_tuple):
        try:
            if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
                (pathnr,path,file_name,ctime,dev,inode,size_file)=index_tuple
            else:
                (pathnr,path,file_name,ctime,dev,inode)=index_tuple

            item = self.idfunc(inode,dev)

            self.groups_tree.delete(item)
            self.tagged_discard(item)

            if item==self.selected[self.groups_tree]:
                self.selected[self.groups_tree]=None

            #to bedzie przeliczone
            #self.tree_children_sub[group_id].remove(item)
        except Exception as e:
            self.selected[self.groups_tree]=None
            l_error(f'file_remove_callback,{size},{group_id},{index_tuple},{e}')

    @logwrapper
    def group_remove_callback_schedule(self,group_id):
        self.group_remove_callback_deque_append(group_id)

    @logwrapper
    def group_remove_callback(self,group_id):
        try:
            self.groups_tree.delete(group_id)

            if item:=self.selected[self.groups_tree]:
                if self.id2group[item]==group_id:
                    self.selected[self.groups_tree]=None

            #to bedzie przeliczone
            #self.tree_children[self.groups_tree].remove(group_id)
        except Exception as e:
            self.selected[self.groups_tree]=None
            l_error(f'group_remove_callback,{group_id},{e}')

    @catched
    def create_my_prev_next_dicts(self,tree):
        my_next_dict = self.my_next_dict[tree]={}
        my_prev_dict = self.my_prev_dict[tree]={}
        prev2,prev1 = None,None

        children = self.tree_children[tree]=tree.get_children()

        if tree==self.groups_tree:
            self_tree_children_sub = self.tree_children_sub={}

        if top_nodes := children:
            self.first_node[tree]=first=top_nodes[0]
            tree_get_children = tree.get_children
            for top_node in top_nodes:
                prev2,prev1 = prev1,top_node
                my_next_dict[prev2],my_prev_dict[prev1] = prev1,prev2

                if sub_children := tree_get_children(top_node):
                    self_tree_children_sub[top_node] = sub_children

                    for subnode in sub_children:
                        prev2,prev1 = prev1,subnode
                        my_next_dict[prev2],my_prev_dict[prev1] = prev1,prev2

            my_next_dict[prev1],my_prev_dict[first] = first,prev1

    @logwrapper
    def data_precalc(self):
        self.status(STR('Precalculating data...'))

        self.create_my_prev_next_dicts(self.groups_tree)
        self_tree_children = self.tree_children

        group_number=len(self_tree_children[self.groups_tree])

        self.status_groups_configure(text=fnumber(group_number) + ' ',image=self.ico['warning' if self.cfg_get(CFG_KEY_SHOW_MODE)!='0' else 'empty'],compound='right',width=80,anchor='w')

        self.status_mode.configure(text='SIMILARITY Mode' if self.operation_mode==MODE_SIMILARITY else 'GPS Mode' if self.operation_mode==MODE_GPS else STR('File hash mode') if group_number>0 else '')

        path_stat_size={}
        path_stat_size_get=path_stat_size.get

        path_stat_quant={}
        path_stat_quant_get=path_stat_quant.get

        self_id2group = self.id2group = {}

        self.biggest_file_of_path.clear()
        self.biggest_file_of_path_id.clear()
        self_biggest_file_of_path = self.biggest_file_of_path
        self_biggest_file_of_path_get = self_biggest_file_of_path.get
        self_biggest_file_of_path_id = self.biggest_file_of_path_id

        self_idfunc=self.idfunc

        self_hash_to_size = self.hash_to_size
        self_files_of_groups_filtered_by_mode = self.files_of_groups_filtered_by_mode

        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            for group_index,items_set in dude_core.files_of_images_groups.items():
                group_id = group_index
                if group_id in self_files_of_groups_filtered_by_mode:
                    for pathnr,path,file,ctime,dev,inode,size in items_set:
                        if (dev,inode) in self_files_of_groups_filtered_by_mode[group_id]:
                            item_id = self_idfunc(inode,dev)
                            self_id2group[item_id]=(group_id,ctime)
                            path_index=(pathnr,path)
                            path_stat_size[path_index] = path_stat_size_get(path_index,0) + size
                            path_stat_quant[path_index] = path_stat_quant_get(path_index,0) + 1

                            if size>self_biggest_file_of_path_get(path_index,0):
                                self_biggest_file_of_path[path_index]=size
                                self_biggest_file_of_path_id[path_index]=item_id

        else:
            for size,size_dict in dude_core.files_of_size_of_hash_items():
                for group_id,group_dict in size_dict.items():
                    if group_id in self_files_of_groups_filtered_by_mode:
                        for pathnr,path,file,ctime,dev,inode in group_dict:
                            if (dev,inode) in self_files_of_groups_filtered_by_mode[group_id]:
                                item_id = self_idfunc(inode,dev)
                                self_id2group[item_id]=(group_id,ctime)
                                path_index=(pathnr,path)
                                path_stat_size[path_index] = path_stat_size_get(path_index,0) + size
                                path_stat_quant[path_index] = path_stat_quant_get(path_index,0) + 1

                                if size>self_biggest_file_of_path_get(path_index,0):
                                    self_biggest_file_of_path[path_index]=size
                                    self_biggest_file_of_path_id[path_index]=item_id

                        if group_id not in self_hash_to_size:
                            print('Qriozum !!!',group_id,size)

        self_tree_children_sub = self.tree_children_sub

        self_tree_children_self_groups_tree = self_tree_children[self.groups_tree]

        self_groups_tree_item_to_data = self.groups_tree_item_to_data

        self.path_stat_list_size=tuple(sorted([(pathnr,path,number) for (pathnr,path),number in path_stat_size.items()],key=lambda x : x[2],reverse=True))
        self.path_stat_list_quant=tuple(sorted([(pathnr,path,number) for (pathnr,path),number in path_stat_quant.items()],key=lambda x : x[2],reverse=True))
        self.groups_combos_size = tuple(sorted([(group_item,sum([self_groups_tree_item_to_data[item][1] for item in self_tree_children_sub[group_item]])) for group_item in self_tree_children_self_groups_tree],key = lambda x : x[1],reverse = True))

        self.groups_combos_quant = tuple(sorted([(group_item,len(self_tree_children_sub[group_item])) for group_item in self_tree_children_self_groups_tree],key = lambda x : x[1],reverse = True))
        self.status('')

        if not self_tree_children_self_groups_tree:
            self.tree_folder_update_none()
            self.reset_sels()

    @logwrapper
    def initial_focus(self):
        if children := self.tree_children[self.groups_tree]:
            first_node_file=self.tree_children_sub[children[0]][0]
            self.groups_tree.focus_set()
            self.groups_tree_focus(first_node_file)
            self.groups_tree_see(first_node_file)
            self.groups_tree_sel_change(first_node_file)
        else:
            self.tree_folder_update_none()
            self.reset_sels()

    @block_and_log
    def groups_show(self):
        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            self.groups_tree.heading('#0',text=STR('GROUP/Scan Path'),anchor='w')
            self.folder_tree.heading('#0',text=STR('GROUP'),anchor='w')

        else:
            self.groups_tree.heading('#0',text=STR('File hash/Scan Path'),anchor='w')
            self.folder_tree.heading('#0',text=STR('File hash'),anchor='w')

        self_idfunc=self.idfunc = (lambda i,d : '%s-%s' % (i,d)) if len(dude_core.devs)>1 else (lambda i,d : str(i))

        self_status=self.status

        self_status(STR('Cleaning tree...'))
        self.reset_sels()
        self_groups_tree = self.groups_tree

        self_groups_tree.delete(*self.tree_children[self_groups_tree])

        self.selected[self.groups_tree]=None
        self.sel_full_path_to_file=''

        show_mode = self.cfg_get(CFG_KEY_SHOW_MODE)
        show_full_hash=self.cfg_get_bool(CFG_KEY_SHOW_FULL_FILE_HASH)
        show_full_paths=self.cfg_get_bool(CFG_KEY_FULL_PATHS)

        self_status(STR('Rendering data...'))

        show_mode_cross=bool(show_mode=='1')
        show_mode_same_dir=bool(show_mode=='2')

        self.tagged.clear()

        self_HASH_GROUP = self.HASH_GROUP
        self_FILE = self.FILE
        self_NOTAG = self.NOTAG
        self_groups_tree_insert=self_groups_tree.insert
        self_groups_tree_item_to_data = self.groups_tree_item_to_data = {}
        self_iid_to_size=self.iid_to_size
        self.iid_to_size.clear()
        localtime_catched_local = localtime_catched
        dude_core_scanned_paths=dude_core.scanned_paths
        self_icon_nr=self.icon_nr
        local_bytes_to_str = bytes_to_str

        files_of_groups_filtered_by_mode=self.files_of_groups_filtered_by_mode=defaultdict(set)

        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            #####################################################

            for group_index,items_set in dude_core.files_of_images_groups.items():
                group_id = group_index
                size_str_group = ''
                size = 0
                size_h_group = ''
                instances_str = len(items_set)

                if show_mode_cross:
                    is_cross_group = bool(len({pathnr for pathnr,path,file,ctime,dev,inode,size in items_set})>1)
                    if not is_cross_group:
                        continue
                elif show_mode_same_dir:
                    hist=defaultdict(int)
                    for pathnr,path,file,ctime,dev,inode,size in items_set:
                        hist[(pathnr,path)]+=1
                    if not any(val for val in hist.values() if val>1):
                        continue

                group_item=self_groups_tree_insert('','end',group_id, values=('','','',size_str_group,size_h_group,'','','',group_id,instances_str,instances_str,'',self_HASH_GROUP),tags=self_HASH_GROUP,open=True,text = group_id)
                #kind,group_id,(pathnr,path,file,ctime,dev,inode)
                self_groups_tree_item_to_data[group_item]=(self_HASH_GROUP,size,group_id,(None,None,None,None,None,None) )

                files_of_groups_filtered_by_mode_group_index_add = files_of_groups_filtered_by_mode[group_index].add
                for pathnr,path,file,ctime,dev,inode,size in sorted(items_set,key=lambda x : (x[6],x[0],x[1],x[2]),reverse=True):
                    if show_mode_same_dir:
                        if hist[(pathnr,path)]==1:
                            continue

                    files_of_groups_filtered_by_mode_group_index_add( (dev,inode) )

                    #print(pathnr,path,file,mtime,ctime,dev,inode,size)
                    iid=self_idfunc(inode,dev)
                    self_iid_to_size[iid]=size

                    size_str = str(size)
                    size_h = local_bytes_to_str(size)

                    #self_groups_tree["columns"]=('pathnr','path','file','size','size_h','ctime','dev','inode','group_id','instances','instances_h','ctime_h','kind')
                    file_item = self_groups_tree_insert(group_item,'end',iid, values=(\
                                str(pathnr),path,file,size_str,\
                                size_h,\
                                str(ctime),str(dev),str(inode),group_id,\
                                '','',\
                                strftime('%Y/%m/%d %H:%M:%S',localtime_catched_local(ctime//1000000000)),self_FILE),tags=self_NOTAG,text=dude_core_scanned_paths[pathnr] if show_full_paths else '',image=self_icon_nr[pathnr]) #DE_NANO= 1_000_000_000

                    #kind,group_id,index_tuple
                    #kind,group_id,(pathnr,path,file,ctime,dev,inode)
                    self_groups_tree_item_to_data[file_item]=(self_FILE,size,group_id, (pathnr,path,file,ctime,dev,inode) )
        else:
            #####################################################

            sizes_counter=0

            dude_core_file_hash_cut_len=dude_core.file_hash_cut_len

            for size,size_dict in dude_core.files_of_size_of_hash_items() :
                size_h = local_bytes_to_str(size)
                size_str = str(size)
                if not sizes_counter%128:
                    self_status('Rendering data... (%s)' % size_h)

                sizes_counter+=1
                for group_id,group_dict in size_dict.items():
                    if show_mode_cross:
                        is_cross_group = bool(len({pathnr for pathnr,path,file,ctime,dev,inode in group_dict})>1)
                        if not is_cross_group:
                            continue
                    elif show_mode_same_dir:
                        hist=defaultdict(int)
                        for pathnr,path,file,ctime,dev,inode in group_dict:
                            hist[(pathnr,path)]+=1
                        if not any(val for val in hist.values() if val>1):
                            continue

                    #self_groups_tree["columns"]=('pathnr','path','file','size','size_h','ctime','dev','inode','group_id','instances','instances_h','ctime_h','kind')
                    instances_str=str(len(group_dict))
                    group_item=self_groups_tree_insert('','end',group_id, values=('','','',size_str,size_h,'','','',group_id,instances_str,instances_str,'',self_HASH_GROUP),tags=self_HASH_GROUP,open=True,text= group_id if show_full_hash else group_id[:dude_core_file_hash_cut_len])

                    #kind,group_id,index_tuple
                    #kind,group_id,(pathnr,path,file,ctime,dev,inode)
                    self_groups_tree_item_to_data[group_item]=(self_HASH_GROUP,size,group_id,(None,None,None,None,None,None) )
                    files_of_groups_filtered_by_mode_group_add = files_of_groups_filtered_by_mode[group_id].add

                    for pathnr,path,file,ctime,dev,inode in sorted(group_dict,key = lambda x : x[0]):
                        if show_mode_same_dir:
                            if hist[(pathnr,path)]==1:
                                continue

                        files_of_groups_filtered_by_mode_group_add( (dev,inode) )

                        iid=self_idfunc(inode,dev)
                        self_iid_to_size[iid]=size

                        file_item = self_groups_tree_insert(group_item,'end',iid, values=(\
                                str(pathnr),path,file,size_str,\
                                '',\
                                str(ctime),str(dev),str(inode),group_id,\
                                '','',\
                                strftime('%Y/%m/%d %H:%M:%S',localtime_catched_local(ctime//1000000000)),self_FILE),tags=self_NOTAG,text=dude_core_scanned_paths[pathnr] if show_full_paths else '',image=self_icon_nr[pathnr]) #DE_NANO= 1_000_000_000

                        #kind,group_id,index_tuple
                        #kind,group_id,(pathnr,path,file,ctime,dev,inode)
                        self_groups_tree_item_to_data[file_item]=(self_FILE,size,group_id, (pathnr,path,file,ctime,dev,inode) )

            self.hash_to_size={group_id:size for size,size_dict in dude_core.files_of_size_of_hash.items() for group_id in size_dict }

        self.data_precalc()

        #####################################################

        if self.column_sort_last_params[self_groups_tree]!=self.column_groups_sort_params_default:
            #defaultowo po size juz jest, nie trzeba tracic czasu
            self.column_sort(self_groups_tree)
        else:
            self.column_sort_set_arrow(self_groups_tree)
            #self.create_my_prev_next_dicts(self_groups_tree)

        self.initial_focus()
        self.calc_mark_stats_groups()

        #self.menu_enable()
        self_status('')

        self.tree_configure(self_groups_tree)

    @block_and_log
    def groups_tree_update_group_and_path(self,configure_icon=False):
        self.status(STR('Updating items ...'))
        self.main_update()

        show_full_hash=self.cfg_get_bool(CFG_KEY_SHOW_FULL_FILE_HASH)
        show_full_paths=self.cfg_get_bool(CFG_KEY_FULL_PATHS)

        self_idfunc=self.idfunc
        dude_core_file_hash_cut_len=dude_core.file_hash_cut_len

        self_groups_tree_item=self.groups_tree.item
        self_icon_nr=self.icon_nr
        dude_core_scanned_paths=dude_core.scanned_paths
        self_hash_to_size=self.hash_to_size
        self_groups_tree_item_to_data = self.groups_tree_item_to_data
        for size,size_dict in dude_core.files_of_size_of_hash_items() :
            for group_id,group_dict in size_dict.items():
                if group_id in self_hash_to_size:
                    if group_id in self_groups_tree_item_to_data:# dla cross paths moze nie istniec item group_id
                        self_groups_tree_item(group_id,text=group_id if show_full_hash else group_id[:dude_core_file_hash_cut_len])
                        for pathnr,path,file,ctime,dev,inode in group_dict:
                            if configure_icon:
                                self_groups_tree_item(self_idfunc(inode,dev),image=self_icon_nr[pathnr],text=dude_core_scanned_paths[pathnr] if show_full_paths else '')
                            else:
                                self_groups_tree_item(self_idfunc(inode,dev),text=dude_core_scanned_paths[pathnr] if show_full_paths else '')

        self.status('')

    def groups_tree_update_none(self):
        self.groups_tree.selection_remove(self.groups_tree.selection())

    def groups_tree_update(self,item):
        self_groups_tree = self.groups_tree

        self.semi_selection(self_groups_tree,item)

        self.tree_see_wrapper(self_groups_tree,item)

    def tree_folder_update_none(self):
        self.folder_tree_configure(takefocus=False)

        if self.current_folder_items:
            self.folder_tree_delete(*self.current_folder_items)
            self.selected[self.folder_tree]=None

        self.status_folder_size_configure(text=' ')
        self.status_folder_quant_configure(text=' ')

        self.status_path_configure(text='')
        self.current_folder_items=()

        self.current_folder_items_tagged_clear()

    @block
    def tree_folder_update(self,arbitrary_path=None):
        ftree = self.folder_tree
        self.folder_tree_configure(takefocus=False)

        current_path=arbitrary_path if arbitrary_path else self.sel_path_full

        if not current_path:
            return False

        show_full_hash=self.cfg_get_bool(CFG_KEY_SHOW_FULL_FILE_HASH)

        col_sort,sort_index,is_numeric,reverse,updir_code,dir_code,non_dir_code = self.column_sort_last_params[ftree]
        sort_index_local=sort_index-1

        i=0
        sort_val_func = int if is_numeric else lambda x : x

        self_idfunc=self.idfunc

        self_id2group=self.id2group
        dude_core_file_hash_cut_len=dude_core.file_hash_cut_len
        dude_core_files_of_size_of_hash=dude_core.files_of_size_of_hash
        dude_core_files_of_images_groups = dude_core.files_of_images_groups

        NONE_ICON=''
        FOLDER_ICON=self.ico_folder
        HARDLINK_ICON=self.ico_hardlink
        FILE_SOFT_LINK_ICON=self.ico_softlink
        DIR_SOFT_LINK_ICON=self.ico_softlink_dir

        self_DIRLINK = self.DIRLINK
        self_LINK = self.LINK
        self_DIR = self.DIR
        self_SINGLE = self.SINGLE
        self_SINGLEHARDLINKED = self.SINGLEHARDLINKED
        self_FILE = self.FILE
        self_MARK = self.MARK
        self_NOTAG = self.NOTAG

        local_bytes_to_str = bytes_to_str

        self_tagged=self.tagged
        self_current_folder_items_tagged=self.current_folder_items_tagged
        self_current_folder_items_tagged_add=self_current_folder_items_tagged.add
        self_current_folder_items_tagged.clear()
        current_folder_items_tagged_size=0

        local_strftime = strftime
        local_localtime_catched = localtime_catched
        folder_items=set()
        folder_items_add=folder_items.add

        if self.two_dots_condition(current_path):
            values=('..','','',self.UPDIR,'',0,'',0,'',0,'')
            folder_items_add((updir_code,sort_val_func(values[sort_index_local]),'0UP','',values,self_DIR,''))

        operation_mode = self.operation_mode
        operation_mode_images = bool(operation_mode in (MODE_SIMILARITY,MODE_GPS))
        operation_mode_images_gps = bool(operation_mode==MODE_GPS)
        #############################################
        try:
            with scandir(current_path) as res:
                for entry in res:
                    name,isdir,is_link=entry.name,entry.is_dir(),entry.is_symlink()

                    if is_link:
                        values = (name,'','',self_DIRLINK if isdir else self_LINK,'','0','','0','','1','')
                        folder_items_add((dir_code if isdir else non_dir_code,sort_val_func(values[sort_index_local]),('%sDL' % i) if isdir else ('%sFL' % i),'',values,self_DIR if isdir else self_LINK,DIR_SOFT_LINK_ICON if isdir else FILE_SOFT_LINK_ICON))
                        i+=1
                    else:
                        try:
                            stat_res = stat(entry)
                        except Exception as e:
                            self.status(str(e))
                            continue
                        else:
                            dev,inode = stat_res.st_dev,stat_res.st_ino
                            if isdir:
                                values = (name,str(dev),str(inode),self_DIR,'','0','','0','','1','')
                                folder_items_add((dir_code,sort_val_func(values[sort_index_local]),'%sD' % i,'',values,self_DIR,FOLDER_ICON))

                                i+=1
                            elif entry.is_file():
                                ctime,size_num = stat_res.st_ctime_ns,stat_res.st_size
                                file_id=self_idfunc(inode,dev)

                                ctime_h = local_strftime('%Y/%m/%d %H:%M:%S',local_localtime_catched(ctime//1000000000)) #DE_NANO

                                size_h=local_bytes_to_str(size_num)

                                item_rocognized=True
                                if file_id in self_id2group:
                                    group_id,core_ctime=self_id2group[file_id]

                                    if ctime != core_ctime:
                                        item_rocognized=False
                                    else:
                                        values = (name,str(dev),str(inode),self_FILE,group_id,str(size_num),size_h,str(ctime),ctime_h,instances_both := str(len(dude_core_files_of_images_groups[group_id]) if operation_mode_images else len(dude_core_files_of_size_of_hash[size_num][group_id])),instances_both)
                                        in_tagged=bool(file_id in self_tagged)
                                        if in_tagged:
                                            self_current_folder_items_tagged_add(file_id)
                                            current_folder_items_tagged_size+=size_num

                                        folder_items_add((non_dir_code,sort_val_func(values[sort_index_local]),file_id,group_id if show_full_hash else group_id[:dude_core_file_hash_cut_len],values,self_MARK if in_tagged else self_NOTAG,NONE_ICON))
                                else:
                                    item_rocognized=False

                                if not item_rocognized:
                                    nlink = stat_res.st_nlink
                                    values = (name,str(dev),str(inode),self_SINGLEHARDLINKED if nlink>1 else self_SINGLE,'',str(size_num),size_h,str(ctime),ctime_h,'1','')

                                    folder_items_add((non_dir_code,sort_val_func(values[sort_index_local]),'%sO' % i,'(%s)' % nlink if nlink>1 else '',values,self_SINGLE,HARDLINK_ICON if nlink>1 else NONE_ICON))

                                    i+=1
                            else:
                                l_error('another: %s:%s,%s ?',current_path,name,is_link)
                                continue

        except Exception as e:
            self.status(str(e))
            return False

        ############################################################

        if arbitrary_path:
            self.sel_tree = ftree
            self.sel_pathnr = None
            self.sel_file = None
            self.sel_group_id = None
            self.sel_item = None
            self.sel_kind = None

            self.sel_path_set(str(Path(arbitrary_path)))

        ftree_insert=ftree.insert

        if self_current_folder_items := self.current_folder_items:
            self.folder_tree_delete(*self_current_folder_items)
            self.selected[ftree]=None

        try:
            current_folder_items_all=tuple( ( (ftree_insert('','end',iid, text=text, values=values,tags=tag,image=image),values[0],values[3],values[4]) for _,_,iid,text,values,tag,image in sorted(folder_items,reverse=reverse,key=lambda x : (x[0:3]) ) ) )
            self.current_folder_items = tuple([item_tuple[0] for item_tuple in current_folder_items_all])
            #'file','kind','group_id'
            self.current_folder_items_dict = { item_tuple[0]:item_tuple[1:4] for item_tuple in current_folder_items_all }

        except Exception as e:
            self.status(str(e))
            l_error(e)

        self.create_my_prev_next_dicts(ftree)

        if not arbitrary_path:
            try:
                self.semi_selection(ftree,self.sel_item)
                self.tree_see_wrapper(ftree,self.sel_item)
            except Exception as e:
                print('e:',e)

        ftree.update()

        self.status_folder_quant_configure(text=fnumber(len(self_current_folder_items_tagged)))
        self.status_folder_size_configure(text=bytes_to_str(current_folder_items_tagged_size))

        folder_items_len = len(self.current_folder_items)

        self.folder_tree_configure(takefocus=True)

        self.tree_configure(ftree)

        return True

    def update_marks_folder(self):
        self_folder_tree_item=self.folder_tree.item

        self_tagged = self.tagged

        self_MARK = self.MARK
        self_FILE = self.FILE
        self_NOTAG = self.NOTAG

        self.current_folder_items_tagged_clear()
        self_current_folder_items_tagged_add=self.current_folder_items_tagged_add

        for item in self.current_folder_items:
            #cant unset other tags !
            kind = self.current_folder_items_dict[item][1]
            if kind==self_FILE:
                in_tagged=bool(item in self_tagged)
                self_folder_tree_item( item,tags=self_MARK if in_tagged else self_NOTAG)
                if in_tagged:
                    self_current_folder_items_tagged_add(item)

    def calc_mark_stats_groups(self):
        self_tagged = self.tagged
        self.status_all_quant_configure(text=fnumber(len(self_tagged)))
        self_iid_to_size=self.iid_to_size
        self.status_all_size_configure(text=bytes_to_str(sum([self_iid_to_size[iid] for iid in self_tagged])))

    def calc_mark_stats_folder(self):
        self_current_folder_items_tagged = self.current_folder_items_tagged
        self.status_folder_quant_configure(text=fnumber(len(self_current_folder_items_tagged)))

        self_iid_to_size = self.iid_to_size
        self.status_folder_size_configure(text=bytes_to_str(sum(self_iid_to_size[iid] for iid in self_current_folder_items_tagged)))

    def mark_in_specified_group_by_ctime(self, action, group_id, reverse,select=False):
        self_groups_tree = self.groups_tree
        self_tree_children_sub = self.tree_children_sub
        self_groups_tree_item_to_data = self.groups_tree_item_to_data

        item=sorted([ (item,self_groups_tree_item_to_data[item][3][3] ) for item in self_tree_children_sub[group_id]],key=lambda x : int(x[1]),reverse=reverse)[0][0]
        if item:
            action(item,self_groups_tree)
            if select:
                self_groups_tree.focus(item)
                self.groups_tree_sel_change(item)
                self.tree_see_wrapper(self_groups_tree,item)

    def mark_in_specified_group_by_size(self, action, group_id, reverse,select=False):
        self_groups_tree = self.groups_tree
        self_tree_children_sub = self.tree_children_sub
        self_groups_tree_item_to_data = self.groups_tree_item_to_data

        #kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self_groups_tree_item_to_data[item]
        item=sorted([ (item,self_groups_tree_item_to_data[item][1] ) for item in self_tree_children_sub[group_id]],key=lambda x : int(x[1]),reverse=reverse)[0][0]
        if item:
            action(item,self_groups_tree)
            if select:
                self_groups_tree.focus(item)
                self.groups_tree_sel_change(item)
                self.tree_see_wrapper(self_groups_tree,item)

    @block
    def mark_all_by_ctime(self,order_str, action):
        self.status(STR('Un/Setting marking on all files ...'))
        reverse=0 if order_str=='oldest' else 1

        self_mark_in_specified_group_by_ctime = self.mark_in_specified_group_by_ctime
        _ = { self_mark_in_specified_group_by_ctime(action, group_id, reverse) for group_id in self.tree_children[self.groups_tree] }

        self.update_marks_folder()
        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    @block
    def mark_all_by_size(self, action, reverse):
        self.status(STR('Un/Setting marking on all files ...'))

        self_mark_in_specified_group_by_size = self.mark_in_specified_group_by_size
        _ = { self_mark_in_specified_group_by_size(action, group_id, reverse) for group_id in self.tree_children[self.groups_tree] }

        self.update_marks_folder()
        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    @block
    def mark_in_group_by_ctime(self,order_str,action):
        self.status(STR('Un/Setting marking in group ...'))
        reverse=0 if order_str=='oldest' else 1
        self.mark_in_specified_group_by_ctime(action,self.sel_group_id,reverse,True)
        self.update_marks_folder()
        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    @block
    def mark_in_group_by_size(self,action,reverse):
        self.status(STR('Un/Setting marking in group ...'))

        self.mark_in_specified_group_by_size(action,self.sel_group_id,reverse,True)

        self.update_marks_folder()
        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    def mark_in_specified_hash_group(self,action,group_id):
        self_groups_tree = self.groups_tree
        _ = { action(item,self_groups_tree) for item in self.tree_children_sub[group_id] }

    @block
    def mark_in_group(self,action):
        self.status(STR('Un/Setting marking in group ...'))
        self.mark_in_specified_hash_group(action,self.sel_group_id)
        self.update_marks_folder()
        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    @block
    def mark_on_all(self,action):
        self.status(STR('Un/Setting marking on all files ...'))
        self_mark_in_specified_hash_group = self.mark_in_specified_hash_group
        _ = { self_mark_in_specified_hash_group(action,group_id) for group_id in self.tree_children[self.groups_tree] }

        self.update_marks_folder()
        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    @block
    def mark_in_folder(self,action):
        self.status(STR('Un/Setting marking in folder ...'))
        self_groups_tree = self.groups_tree
        self_folder_tree = self.folder_tree
        self_FILE=self.FILE
        self_current_folder_items=self.current_folder_items

        self_current_folder_items_dict = self.current_folder_items_dict

        _ = { (action(item,self_folder_tree),action(item,self_groups_tree)) for item in self_current_folder_items if self_current_folder_items_dict[item][1]==self_FILE }

        self.calc_mark_stats_groups()
        self.calc_mark_stats_folder()

    def set_mark(self,item,tree):
        tree.item(item,tags=self.MARK)
        self.tagged_add(item)
        self_current_folder_items_tagged_add = self.current_folder_items_tagged_add
        if item in self.current_folder_items:
            self_current_folder_items_tagged_add(item)

    def unset_mark(self,item,tree):
        tree.item(item,tags=self.NOTAG)
        self.tagged_discard(item)
        self.current_folder_items_tagged_discard(item)

    def invert_mark(self,item,tree):
        if self.NOTAG in tree.item(item)['tags']:
            tree.item(item,tags=self.MARK)
            self.tagged_add(item)
            self.current_folder_items_tagged_add(item)
        else:
            tree.item(item,tags=self.NOTAG)
            self.tagged_discard(item)
            self.current_folder_items_tagged_discard(item)

    @block_and_log
    def action_on_path(self,path_param,action,all_groups=True):
        self.status(STR('Un/Setting marking in subdirectory ...'))

        if all_groups:
            group_range = self.tree_children[self.groups_tree]
        else :
            group_range = [str(self.sel_group_id)]

        sel_count=0
        self_item_full_path = self.item_full_path

        dude_core_name_func = dude_core.name_func
        path_param_abs = dude_core.name_func(normpath(abspath(path_param)).rstrip(sep))

        for group_item in group_range:
            for item in self.tree_children_sub[group_item]:
                fullpath = dude_core_name_func(self_item_full_path(item))

                if fullpath.startswith(path_param_abs + sep):
                    action(item,self.groups_tree)
                    sel_count+=1

        if not sel_count :
            self.get_info_dialog_on_main().show('No files found for specified path',path_param_abs)
        else:
            self.status(f'Subdirectory action. {sel_count} File(s) Found')
            self.update_marks_folder()
            self.calc_mark_stats_groups()
            self.calc_mark_stats_folder()

    def mark_expression(self,action,prompt,all_groups=True):
        tree=self.main.focus_get()
        tree_index = self.tree_index[tree]

        cfg_key = CFG_KEY_MARK_STRING_0 if tree_index==0 else CFG_KEY_MARK_STRING_1
        cfg_key_re = CFG_KEY_MARK_RE_0 if tree_index==0 else CFG_KEY_MARK_RE_1

        if tree in self.expr_by_tree:
            initialvalue=self.expr_by_tree[tree]
        else:
            initialvalue=self.cfg.get(cfg_key)

        if tree in self.expr_by_tree_re:
            initialvalue_re=self.expr_by_tree_re[tree]
        else:
            initialvalue_re=self.cfg.get(cfg_key_re)

        if tree==self.groups_tree:
            range_str = ' (' + ( STR('all groups') if all_groups else STR('selected group') ) + ')'
            title=STR('Specify expression for full file path.')
        else:
            range_str = ''
            title=STR('Specify expression for file names in selected directory.')

        if tree==self.groups_tree:
            self.get_mark_dialog_on_groups().show(title,prompt + f'{range_str}', initial=initialvalue,checkbutton_text=' ' + STR('treat as a regular expression'),checkbutton_initial=initialvalue_re)
            res_code = self.mark_dialog_on_groups.res_bool
            use_reg_expr = self.mark_dialog_on_groups.check_val.get()
            self.expr_by_tree[tree] = expression = self.mark_dialog_on_groups.entry_val.get()
        else:
            self.get_mark_dialog_on_folder().show(title,prompt + f'{range_str}', initial=initialvalue,checkbutton_text=' ' + STR('treat as a regular expression'),checkbutton_initial=initialvalue_re)
            res_code = self.mark_dialog_on_folder.res_bool
            use_reg_expr = self.mark_dialog_on_folder.check_val.get()
            self.expr_by_tree[tree] = expression = self.mark_dialog_on_folder.entry_val.get()

        items=[]
        items_append = items.append
        use_reg_expr_info = '(regular expression)' if use_reg_expr else ''

        self.cfg.set(cfg_key,expression)
        self.cfg.set_bool(cfg_key_re,use_reg_expr)

        if res_code:
            self_item_full_path = self.item_full_path

            if tree==self.groups_tree:
                group_range = self.tree_children[tree] if all_groups else [str(self.sel_group_id)]

                for group_item in group_range:
                    for item in self.tree_children_sub[group_item]:
                        fullpath = self_item_full_path(item)
                        try:
                            if (use_reg_expr and search(expression,fullpath)) or (not use_reg_expr and fnmatch(fullpath,expression) ):
                                items_append(item)
                        except Exception as e:
                            self.get_info_dialog_on_main().show('expression Error !',f'expression:"{expression}"  {use_reg_expr_info}\n\nERROR:{e}')
                            tree.focus_set()
                            return
            else:
                self_current_folder_items_dict = self.current_folder_items_dict

                for item in self.current_folder_items:
                    if self_current_folder_items_dict[item][1]==self.FILE:
                        file=self_current_folder_items_dict[item][0]
                        try:
                            if (use_reg_expr and search(expression,file)) or (not use_reg_expr and fnmatch(file,expression) ):
                                items_append(item)
                        except Exception as e:
                            self.get_info_dialog_on_main().show('expression Error !',f'expression:"{expression}"  {use_reg_expr_info}\n\nERROR:{e}')
                            tree.focus_set()
                            return

            if items:
                self.main_config(cursor="watch")
                self.menu_disable()
                self.main_update()

                first_item=items[0]

                tree.focus(first_item)
                self.tree_see_wrapper(tree,first_item)

                if tree==self.groups_tree:
                    for item in items:
                        action(item,tree)

                    self.groups_tree_sel_change(first_item)
                else:
                    for item in items:
                        action(item,self.groups_tree)
                        action(item,self.folder_tree)

                    self.folder_tree_sel_change(first_item)

                self.update_marks_folder()
                self.calc_mark_stats_groups()
                self.calc_mark_stats_folder()

                self.main_config(cursor="")
                self.menu_enable()
                self.main_update()

            else:
                self.info_dialog_on_mark[self.sel_tree].show('No files found.',f'expression:"{expression}"  {use_reg_expr_info}\n')

        tree.focus_set()

    @logwrapper
    def mark_subpath(self,action,all_groups=True):
        initialdir = self.last_dir if self.last_dir else self.cwd
        if path:=askdirectory(title=STR('Select Directory'),initialdir=initialdir,parent=self.main):
            self.last_dir = path
            self.action_on_path(path,action,all_groups)

    def goto_next_mark_menu(self,direction,go_to_no_mark=False):
        tree=self.sel_tree
        self.goto_next_mark(tree,direction,go_to_no_mark)

    @block
    def goto_next_mark(self,tree,direction,go_to_no_mark=False):
        if go_to_no_mark:
            status= 'selecting next not marked item' if direction==1 else 'selecting prev not marked item'
        else:
            status ='selecting next marked item' if direction==1 else 'selecting prev marked item'

        current_item = self.sel_item
        self_sel_item = self.sel_item

        next_dict = self.my_next_dict[tree] if direction==1 else self.my_prev_dict[tree]

        self_hash_to_size = self.hash_to_size
        self_tagged = self.tagged

        while current_item:
            current_item = next_dict[current_item]
            item_taggged = bool(current_item in self_tagged)

            if (item_taggged and not go_to_no_mark) or (go_to_no_mark and not item_taggged and current_item not in self_hash_to_size):
                self.semi_selection(tree,current_item)
                self.tree_see_wrapper(tree,current_item)

                if tree==self.groups_tree:
                    self.groups_tree_sel_change(current_item)
                else:
                    self.folder_tree_sel_change(current_item)

                self.status(status)

                break

            if current_item==self_sel_item:
                self.status('%s ... (no file)' % status)
                break

    @block
    def goto_max_group(self,size_flag=0,direction=1):
        if self.groups_combos_size:
            #self.status(f'Setting dominant group ...')
            working_index = self.dominant_groups_index[size_flag]
            working_index = (working_index+direction) % len(self.groups_combos_size)
            temp=str(working_index)
            working_dict = self.groups_combos_size if size_flag else self.groups_combos_quant

            biggest_group,biggest_group_size_sum = working_dict[working_index]

            if biggest_group:
                self.group_select_and_focus_child(biggest_group)

                self.dominant_groups_index[size_flag] = int(temp)
                info = bytes_to_str(biggest_group_size_sum) if size_flag else str(biggest_group_size_sum)
                self.status(f'Dominant (index:{working_index}) group ({self.BY_WHAT[size_flag]}: {info})',image=self.ico['dominant_size' if size_flag else 'dominant_quant'])

    @block
    def goto_max_folder(self,size_flag=0,direction=1):
        if self.path_stat_list_size:
            #self.status(f'Setting dominant folder ...')
            working_index = self.dominant_groups_folder[size_flag]
            working_index = (working_index+direction) % len(self.path_stat_list_size)
            temp = str(working_index)
            working_dict = self.path_stat_list_size if size_flag else self.path_stat_list_quant

            pathnr,path,num = working_dict[working_index]

            item=self.biggest_file_of_path_id[(pathnr,path)]

            self.groups_tree_focus(item)
            self.groups_tree_sel_change(item,change_status_line=False)

            try:
                self.groups_tree_see(self.tree_children_sub[self.sel_group_id][-1])
                self.groups_tree_see(self.sel_group_id)
                self.groups_tree_see(item)
            except Exception :
                pass

            self.folder_tree.update()

            try:
                self.folder_tree.focus_set()
                self.folder_tree.focus(item)
                self.folder_tree_sel_change(item,change_status_line=False)
                self.folder_tree_see(item)
            except Exception :
                pass

            self.groups_tree_update(item)

            self.dominant_groups_folder[size_flag] = int(temp)
            info = bytes_to_str(num) if size_flag else str(num)
            self.status(f'Dominant (index:{working_index}) folder ({self.BY_WHAT[size_flag]}: {info})',image=self.ico['dominant_size' if size_flag else 'dominant_quant'])

    def item_full_path(self,item):
        kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.groups_tree_item_to_data[item]
        return abspath(dude_core.get_full_path_scanned(pathnr,path,file))

    def file_check_state(self,item):
        fullpath = self.item_full_path(item)
        l_info('checking file: %s',fullpath)
        try:
            stat_res = stat(fullpath)
            ctime_check=int(stat_res.st_ctime_ns)
        except Exception as e:
            self.status(str(e))
            mesage = f'can\'t check file: {fullpath}\n\n{e}'
            l_error(mesage)
            return mesage

        if ctime_check != (ctime:=self.groups_tree_item_to_data[item][3][3] ) :
            message = f'ctime inconsistency {ctime_check} vs {ctime}'
            l_error(mesage)
            return message

        return None

    def check_and_auto_mark(self,action,tree):
        #auto mark if nothing is selected
        if not self.tagged and action!=HARDLINK and self.cfg_get_bool(CFG_KEY_AUTO_MARK):
            item = self.sel_item

            try:
                kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self.groups_tree_item_to_data[item]
                print(kind)
                if inode:
                    self.tag_toggle_selected(tree,item)
            except:
                #akcja na dolnym panelu na pliku "pojedynczym"
                pass

    def hide_group (self):
        group_id = self.sel_group_id
        if not group_id:
            return

        if self.cfg_get_bool(CFG_KEY_FORGET_DIALOG):
            dialog = self.get_simple_question_dialog()
            dialog.show(STR('Hide selected group?'),STR('No files will be modified or deleted.\n\nYou will be able to disable the display of this dialog in the settings.') + '\n\n' + STR('To see hidden groups, you will need to run the scan again.') )


            if not dialog.res_bool:
                return

        self.mark_in_group(self.unset_mark)

        #print(f'hide_group:{group_id=}')

        self_tree_children_sub = self.tree_children_sub
        self_tagged = self.tagged

        tuples_to_hide=set()
        tuples_to_hide_add = tuples_to_hide.add

        self_groups_tree_item_to_data = self.groups_tree_item_to_data

        size=0

        images_mode=(False,True)[self.operation_mode in (MODE_SIMILARITY,MODE_GPS)]

        for item in self_tree_children_sub[group_id]:
            #print(f'{item}')
            if images_mode:
                kind,size,group, index_tuple = self_groups_tree_item_to_data[item]
                (pathnr,path,file_name,ctime,dev,inode)=index_tuple
                index_tuple_extended = pathnr,path,file_name,ctime,dev,inode,size
                tuples_to_hide_add(index_tuple_extended)

            else:
                size = self.hash_to_size[group_id]
                index_tuple=self_groups_tree_item_to_data[item][3]
                tuples_to_hide_add(index_tuple)

        self_file_remove_callback = self.file_remove_callback_schedule
        self_group_remove_callback = self.group_remove_callback

        orglist=self.tree_children[self.groups_tree]

        dude_core.hide_group_core(size,group_id,tuples_to_hide,self_file_remove_callback,self_group_remove_callback,self.operation_mode)

        self.data_precalc()
        self.reset_sels()
        #self.initial_focus()
        self.calc_mark_stats_groups()

        newlist=self.tree_children[self.groups_tree]
        item_to_select = self.get_closest_in_groups(orglist,group_id,newlist)

        if item_to_select:
            try:

                self.selected[self.groups_tree] = item_to_select
                self.groups_tree.focus(item_to_select)
                self.groups_tree.focus_set()

                self.groups_tree_sel_change(item_to_select)
                self.groups_tree_see(item_to_select)
            except :
                self.initial_focus()
        else:
            self.initial_focus()

    @block_and_log
    def process_files_in_groups_wrapper(self,action,all_groups):
        processed_items=defaultdict(dict)

        if all_groups:
            scope_title=STR('All marked files.')
        else:
            scope_title=STR('Single group.')

        self_sel_group_id = self.sel_group_id
        self_tagged = self.tagged

        self.check_and_auto_mark(action,self.groups_tree)

        self_tree_children_sub = self.tree_children_sub

        for group_id in self.tree_children[self.groups_tree]:
            index=0
            if all_groups or group_id==self_sel_group_id:
                for item in self_tree_children_sub[group_id]:
                    if item in self_tagged:
                        processed_items[group_id][index]=item
                        index+=1

        self.process_files(action,processed_items,scope_title)

    @block_and_log
    def process_files_in_folder_wrapper(self,action,on_dir_action=False):
        processed_items=defaultdict(dict)

        self_item_full_path = self.item_full_path
        self_tree_children_sub = self.tree_children_sub

        if on_dir_action:
            scope_title=STR('All marked files on selected directory sub-tree.')

            self_tagged = self.tagged

            sel_path_with_sep=self.sel_full_path_to_file.rstrip(sep) + sep
            for group_id in self.tree_children[self.groups_tree]:
                index=0
                for item in self_tree_children_sub[group_id]:
                    if self_item_full_path(item).startswith(sel_path_with_sep):
                        if item in self_tagged:
                            processed_items[group_id][index]=item
                            index+=1
        else:
            scope_title=STR('Selected Directory.')

            self.check_and_auto_mark(action,self.folder_tree)

            self_current_folder_items_tagged = self.current_folder_items_tagged
            self_groups_tree_item_to_data = self.groups_tree_item_to_data
            index = defaultdict(int)
            for item in self.current_folder_items:
                if item in self_current_folder_items_tagged:
                    kind,size,group_id, (pathnr,path,file,ctime,dev,inode) = self_groups_tree_item_to_data[item]
                    processed_items[group_id][index[group_id]]=item
                    index[group_id]+=1

        return self.process_files(action,processed_items,scope_title)

    @restore_status_line
    @block_and_log
    def process_files_check_correctness(self,action,processed_items,remaining_items):
        skip_incorrect = self.cfg_get_bool(CFG_SKIP_INCORRECT_GROUPS)
        show_full_hash=self.cfg_get_bool(CFG_KEY_SHOW_FULL_FILE_HASH)

        self.status(STR('checking data consistency with filesystem state ...'))

        dude_core_check_group_files_state = dude_core.check_group_files_state

        checkres_dict={}
        tuples_to_remove_dict={}

        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            ###############################################################
            self.get_info_dialog_on_main().show(STR('Warning !'),STR('Similarity mode !\nFiles in groups are not exact copies !'))

            for group in processed_items:
                size = 0
                checkres_dict_any = False

                try:
                    #(checkres,tuples_to_remove)=dude_core_check_group_files_state(size,group,True)
                    (checkres_dict[group],tuples_to_remove_dict[group])=dude_core_check_group_files_state(size,group,True)
                    if checkres_dict[group]:
                        checkres_dict_any = True

                except Exception as e:
                    self.get_text_info_dialog().show('Error. dude_core_check_group_files_state error.',str(e) )
                    return self.CHECK_ERR

            if checkres_dict_any:
                self.get_text_info_dialog().show(STR('Error. Inconsistent data.'),STR('Current filesystem state is inconsistent with scanned data.\n\n') + '\n'.join( sum(checkres_dict.values(),[]) ) + STR('\n\nSelected group will be reduced. For complete results re-scanning is recommended.'))
                self.store_text_dialog_fields(self.text_info_dialog)

                orglist=self.tree_children[self.groups_tree]

                for group in processed_items:
                    size = 0
                    dude_core.remove_from_data_pool(size,group,tuples_to_remove_dict[group],self.file_remove_callback,self.group_remove_callback)

                self.data_precalc()

                newlist=self.tree_children[self.groups_tree]
                item_to_select = self.get_closest_in_groups(orglist,group,newlist)

                self.reset_sels()

                if item_to_select:
                    #group node moze zniknac - trzeba zupdejtowac SelXxx
                    self.group_select_and_focus(item_to_select,True)
                else:
                    self.initial_focus()

                self.calc_mark_stats_groups()

                return self.CHECK_ERR

            self.status(STR('checking selection correctness...'))

            incorrect_groups=[]
            incorrect_groups_append = incorrect_groups.append
            if action==HARDLINK:
                for group in processed_items:
                    if len(processed_items[group])==1:
                        incorrect_groups_append(group)
                problem_header = STR('Single file marked')
                problem_message = STR("Mark more files\nor enable option:\n\"Skip groups with invalid selection\"")
            else:
                for group in processed_items:
                    if len(remaining_items[group])==0:
                        incorrect_groups_append(group)

                problem_header = STR('All files marked')
                if action in (SOFTLINK,WIN_LNK):
                    problem_message = STR("Keep at least one file unmarked\nor enable option:\n\"Skip groups with invalid selection\"")
                else:
                    problem_message = STR("Keep at least one file unmarked\nor enable option:\n\"Skip groups with invalid selection\"\nor enable option:\n\"Allow deletion of all copies\"")

            if incorrect_groups:
                if skip_incorrect:

                    incorrect_group_str='\n'.join([group if show_full_hash else group[:dude_core.file_hash_cut_len] for group in incorrect_groups ])
                    header = STR('Warning !') + f'({NAME[action]}). {problem_header}'
                    message = STR("Option \"Skip groups with invalid selection\" is enabled.\n\nFollowing groups will NOT be processed and remain with markings:\n\n") + str(incorrect_group_str)

                    self.get_text_info_dialog().show(header,message)
                    self.store_text_dialog_fields(self.text_info_dialog)

                    self.group_select_and_focus(incorrect_groups[0],True)

                    for group in incorrect_groups:
                        del processed_items[group]
                        del remaining_items[group]

                else:
                    if action==DELETE and self.cfg_get_bool(CFG_ALLOW_DELETE_ALL):
                        self.get_text_ask_dialog().show(STR('Warning !'),STR('Option: \'Allow to delete all copies\' is set.|RED\n\nAll copies may be selected.|RED\n\nProceed ?|RED'))
                        self.store_text_dialog_fields(self.text_ask_dialog)
                        if self.text_ask_dialog.res_bool:
                            return self.CHECK_OK
                    else:
                        header = f'Error ({NAME[action]}). {problem_header}'
                        self.get_info_dialog_on_main().show(header,problem_message)

                    self.group_select_and_focus(incorrect_groups[0],True)
                    return self.CHECK_ERR

            ###############################################################
        else:
            for group_id in processed_items:
                size = self.hash_to_size[group_id]

                checkres_dict_any = False
                try:
                    #(checkres,tuples_to_remove)=dude_core_check_group_files_state(size,group_id)
                    (checkres_dict[group_id],tuples_to_remove_dict[group_id])=dude_core_check_group_files_state(size,group_id)

                    if checkres_dict[group_id]:
                        checkres_dict_any = True
                except Exception as e:
                    self.get_text_info_dialog().show('Error. dude_core_check_group_files_state error.',str(e) )
                    return self.CHECK_ERR

            if checkres_dict_any:
                self.get_text_info_dialog().show(STR('Error. Inconsistent data.'),STR('Current filesystem state is inconsistent with scanned data.\n\n') + '\n'.join( sum(checkres_dict.values(),[]) ) + STR('\n\nSelected group will be reduced. For complete results re-scanning is recommended.'))
                self.store_text_dialog_fields(self.text_info_dialog)

                orglist=self.tree_children[self.groups_tree]

                for group_id in processed_items:
                    size = self.hash_to_size[group_id]

                    dude_core.remove_from_data_pool(size,group_id,tuples_to_remove_dict[group_id],self.file_remove_callback,self.group_remove_callback)

                self.data_precalc()

                newlist=self.tree_children[self.groups_tree]
                item_to_select = self.get_closest_in_groups(orglist,group_id,newlist)

                self.reset_sels()

                if item_to_select:
                    #group_id node moze zniknac - trzeba zupdejtowac SelXxx
                    self.group_select_and_focus(item_to_select,True)
                else:
                    self.initial_focus()

                self.calc_mark_stats_groups()

                return self.CHECK_ERR

            self.status(STR('checking selection correctness...'))

            incorrect_groups=[]
            incorrect_groups_append = incorrect_groups.append
            if action==HARDLINK:
                for group_id in processed_items:
                    if len(processed_items[group_id])==1:
                        incorrect_groups_append(group_id)
                problem_header = STR('Single file marked')
                problem_message = STR("Mark more files\nor enable option:\n\"Skip groups with invalid selection\"")
            else:
                for group_id in processed_items:
                    if len(remaining_items[group_id])==0:
                        incorrect_groups_append(group_id)

                problem_header = STR('All files marked')
                if action in (SOFTLINK,WIN_LNK):
                    problem_message = STR("Keep at least one file unmarked\nor enable option:\n\"Skip groups with invalid selection\"")
                else:
                    problem_message = STR("Keep at least one file unmarked\nor enable option:\n\"Skip groups with invalid selection\"\nor enable option:\n\"Allow deletion of all copies\"")

            if incorrect_groups:
                if skip_incorrect:

                    incorrect_group_str='\n'.join([group_id if show_full_hash else group_id[:dude_core.file_hash_cut_len] for group_id in incorrect_groups ])
                    header = STR('Warning !') + f' ({NAME[action]}). {problem_header}'
                    message = STR('Option "Skip groups with invalid selection" is enabled.\n\nFollowing groups will NOT be processed and remain with markings:') + f"\n\n{incorrect_group_str}"

                    self.get_text_info_dialog().show(header,message)
                    self.store_text_dialog_fields(self.text_info_dialog)

                    self.group_select_and_focus(incorrect_groups[0],True)

                    for group_id in incorrect_groups:
                        del processed_items[group_id]
                        del remaining_items[group_id]

                else:
                    if action==DELETE and self.cfg_get_bool(CFG_ALLOW_DELETE_ALL):
                        self.get_text_ask_dialog().show(STR('Warning !'),STR('Option: \'Allow to delete all copies\' is set.|RED\n\nAll copies may be selected.|RED\n\nProceed ?|RED'))
                        self.store_text_dialog_fields(self.text_ask_dialog)
                        if self.text_ask_dialog.res_bool:
                            return self.CHECK_OK
                    else:
                        header = f'Error ({NAME[action]}). {problem_header}'
                        self.get_info_dialog_on_main().show(header,problem_message)

                    self.group_select_and_focus(incorrect_groups[0],True)
                    return self.CHECK_ERR

        return self.CHECK_OK

    @restore_status_line
    @block_and_log
    def process_files_check_correctness_last(self,action,processed_items,remaining_items):
        self.status(STR('final checking selection correctness'))
        self.main_update()

        self_file_check_state = self.file_check_state
        self_groups_tree_item_to_data = self.groups_tree_item_to_data

        if self.operation_mode in(MODE_SIMILARITY,MODE_GPS):
            if action==HARDLINK:
                for group,items_dict in processed_items.items():
                    #kind,size,group, (pathnr,path,file,ctime,dev,inode)
                    if len({self_groups_tree_item_to_data[item][3][4] for item in items_dict.values()})>1: #dev
                        title=STR("Can't create hardlinks.")
                        message=STR("Files on multiple devices selected.") + f" Group:{group}"
                        l_error(title)
                        l_error(message)
                        self.get_info_dialog_on_main().show(title,message)
                        return self.CHECK_ERR

            for group_id in processed_items:
                for item in remaining_items[group_id].values():
                    if res:=self_file_check_state(item):
                        self.get_info_dialog_on_main().show('Error',res+'\n\n' + STR('No action was taken.\n\nAborting. Please repeat scanning or unmark all files and groups affected by other programs.'))
                        l_error('aborting.')
                        return self.CHECK_ERR
        else:
            if action==HARDLINK:
                for group_id,items_dict in processed_items.items():
                    #kind,size,group_id, (pathnr,path,file,ctime,dev,inode)
                    if len({self_groups_tree_item_to_data[item][3][4] for item in items_dict.values()})>1: #dev
                        title=STR("Can't create hardlinks.")
                        message=STR("Files on multiple devices selected.") + f" group:{group_id}"
                        l_error(title)
                        l_error(message)
                        self.get_info_dialog_on_main().show(title,message)
                        return self.CHECK_ERR

            for group_id in processed_items:
                for item in remaining_items[group_id].values():
                    if res:=self_file_check_state(item):
                        self.get_info_dialog_on_main().show('Error',res+'\n\n' + STR('No action was taken.\n\nAborting. Please repeat scanning or unmark all files and groups affected by other programs.'))
                        l_error('aborting.')
                        return self.CHECK_ERR

        l_info(STR('remaining files checking complete.'))
        return self.CHECK_OK

    @restore_status_line
    @logwrapper
    def process_files_confirm(self,action,processed_items,remaining_items,scope_title):
        self.status(STR('confirmation required...'))
        show_full_path=1

        cfg_show_hash_size = self.cfg_get_bool(CFG_CONFIRM_SHOW_FILE_HASH_SIZE)
        cfg_show_links_targets = self.cfg_get_bool(CFG_CONFIRM_SHOW_LINKSTARGETS)

        message=[]
        message_append = message.append

        action_is_win_lnk = bool(action==WIN_LNK)
        action_is_softlink = bool(action==SOFTLINK)
        softlink_or_win_lnk = bool (action_is_softlink or action_is_win_lnk)

        space_prefix = '  ' if softlink_or_win_lnk and cfg_show_links_targets else ''

        if action_is_win_lnk:
            message_append(STR('Link files will be created with the names of the listed files with the ".lnk" suffix.'))
            message_append(STR('Original files will be removed.'))
            message_append('')

        self_item_full_path = self.item_full_path

        self_groups_tree_item_to_data = self.groups_tree_item_to_data
        size_sum=0

        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            for group,items_dict in processed_items.items():
                group_id = group
                message_append('')

                if cfg_show_hash_size:
                    message_append(STR('GROUP:') + group + '|GRAY')

                for index,item in items_dict.items():
                    kind,size_item,group_item, (pathnr,path,file,ctime,dev,inode) = self_groups_tree_item_to_data[item]
                    size_sum += size_item

                    if action_is_win_lnk:
                        message_append(space_prefix + (self_item_full_path(item) if show_full_path else file) + '(.lnk)|RED' )
                    else:
                        message_append(space_prefix + (self_item_full_path(item) if show_full_path else file) + '|RED' )

                if softlink_or_win_lnk:
                    if remaining_items[group_id]:
                        item = remaining_items[group_id][0]
                        if cfg_show_links_targets:
                            message_append('> %s' % (self_item_full_path(item) if show_full_path else self_groups_tree_item_to_data[item][3][2]) ) #file

            size_info = STR("Processed files size sum : ") + bytes_to_str(size_sum) + "\n"

            trash_info =     STR("\n\nSend to Trash            : ") + (STR("Yes") if self.cfg_get_bool(CFG_SEND_TO_TRASH) else STR("No")) + "|RED"

            head_info = scope_title + trash_info
            if action==DELETE:
                erase_empty_dirs = STR("\nErase empty directories  : ") + (STR('Yes|RED') if self.cfg_get_bool(CFG_ERASE_EMPTY_DIRS) else STR("No"))
                self.get_text_ask_dialog().show(STR('Delete marked files ?'),STR('Scope: ') + head_info + erase_empty_dirs + '\n\n' + size_info + '\n' + '\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True
            elif action_is_softlink:
                self.get_text_ask_dialog().show(STR('Soft-Link marked files to the first unmarked file in the group ?'),STR('Scope: ') + head_info + '\n\n' + size_info + '\n'+'\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True
            elif action_is_win_lnk:
                self.get_text_ask_dialog().show(STR('replace marked files with .lnk files pointing to the first unmarked file in the group ?'),STR('Scope: ') + head_info + '\n\n' + size_info + '\n'+'\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True
            elif action==HARDLINK:
                self.get_text_ask_dialog().show(STR('Hard-Link marked files together in groups ?'),STR('Scope: ') + head_info + '\n\n' + size_info +'\n'+'\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True

            _ = {l_warning(line) for line in message}
            l_warning('###########################################################################################')
            l_warning('Confirmed.')

        else:
            for group_id,items_dict in processed_items.items():
                message_append('')

                size=self.hash_to_size[group_id]

                if cfg_show_hash_size:
                    message_append(STR('File hash:') + group_id + ' size:' + bytes_to_str(size) + '|GRAY')

                for index,item in items_dict.items():
                    size_sum += size
                    kind,size_item,group_item, (pathnr,path,file,ctime,dev,inode) = self_groups_tree_item_to_data[item]

                    if action_is_win_lnk:
                        message_append(space_prefix + (self_item_full_path(item) if show_full_path else file) + '(.lnk)|RED' )
                    else:
                        message_append(space_prefix + (self_item_full_path(item) if show_full_path else file) + '|RED' )

                if softlink_or_win_lnk:
                    if remaining_items[group_id]:
                        item = remaining_items[group_id][0]
                        if cfg_show_links_targets:
                            message_append('> %s' % (self_item_full_path(item) if show_full_path else self_groups_tree_item_to_data[item][3][2]) ) #file

            size_info = STR("Processed files size sum : ") + bytes_to_str(size_sum) + "\n"

            trash_info =     STR("\n\nSend to Trash            : ") + (STR("Yes") if self.cfg_get_bool(CFG_SEND_TO_TRASH) else STR("No")) + "|RED"

            head_info = scope_title + trash_info
            if action==DELETE:
                erase_empty_dirs = STR("\nErase empty directories  : ") + (STR('Yes|RED') if self.cfg_get_bool(CFG_ERASE_EMPTY_DIRS) else STR("No"))
                self.get_text_ask_dialog().show(STR('Delete marked files ?'),STR('Scope: ') + head_info + erase_empty_dirs + '\n\n' + size_info + '\n' + '\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True
            elif action_is_softlink:
                self.get_text_ask_dialog().show(STR('Soft-Link marked files to the first unmarked file in the group ?'),STR('Scope: ') + head_info + '\n\n' + size_info + '\n'+'\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True
            elif action_is_win_lnk:
                self.get_text_ask_dialog().show(STR('replace marked files with .lnk files pointing to the first unmarked file in the group ?'),STR('Scope: ') + head_info + '\n\n' + size_info + '\n'+'\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True
            elif action==HARDLINK:
                self.get_text_ask_dialog().show(STR('Hard-Link marked files together in groups ?'),STR('Scope: ') + head_info + '\n\n' + size_info +'\n'+'\n'.join(message))
                self.store_text_dialog_fields(self.text_ask_dialog)
                if not self.text_ask_dialog.res_bool:
                    return True

            _ = {l_warning(line) for line in message}
            l_warning('###########################################################################################')
            l_warning(STR('Confirmed.'))

        return False

    @block
    def empty_dirs_removal(self,path,report_empty=False):
        removal_func = send2trash if self.cfg_get_bool(CFG_SEND_TO_TRASH) else rmdir

        clean,removed = self.empty_dirs_removal_core(path,removal_func)

        if report_empty and not removed:
            removed.append(STR('No empty subdirectories in:') + '\'' + str(path) + '\'')

        return removed

    def empty_dirs_removal_core(self,path,removal_func):
        result = []
        result_extend = result.extend
        result_append = result.append
        try:
            with scandir(path) as res:
                clean = True
                self_empty_dirs_removal_core = self.empty_dirs_removal_core
                for entry in res:
                    if entry.is_symlink():
                        clean = False
                    elif entry.is_dir():
                        sub_clean,sub_result = self_empty_dirs_removal_core(abspath(path_join(path, entry.name)),removal_func)
                        clean = clean and sub_clean
                        result_extend(sub_result)
                    else:
                        clean = False
            if clean:
                try:
                    l_info('empty_dirs_removal_core %s(%s)',removal_func.__name__,path)
                    removal_func(path)
                    result_append(path)
                except Exception as removal_e:
                    l_error('empty_dirs_removal_core:%s',removal_e)
                    clean = False

            return (clean,result)

        except Exception as e:
            l_error('empty_dirs_removal:%s',e)
            return (False,result)

    def empty_dirs_removal_single(self,path,removal_func):
        try:
            with scandir(path) as res:
                for entry in res:
                    return ''

                try:
                    l_info('empty_dirs_removal_single %s(%s)',removal_func.__name__,path)
                    removal_func(path)
                    return str(path)
                except Exception as removal_e:
                    l_error('empty_dirs_removal_single:%s',removal_e)
                    return f'error (remove {path}): {removal_e}'
        except Exception as e:
            l_error('empty_dirs_removal_single scandir :%s',e)
            return f' error (scandir {path}): {e}'

    def process_files_core(self,action,processed_items,remaining_items):
        to_trash=self.cfg_get_bool(CFG_SEND_TO_TRASH)
        abort_on_error=self.cfg_get_bool(CFG_ABORT_ON_ERROR)
        erase_empty_dirs=self.cfg_get_bool(CFG_ERASE_EMPTY_DIRS)

        self_groups_tree_item_to_data = self.groups_tree_item_to_data
        dude_core_delete_file_wrapper = dude_core.delete_file_wrapper

        dude_core_link_wrapper = dude_core.link_wrapper

        final_info=[]

        self.process_files_counter = 0
        self.process_files_size_sum = 0

        end_message_list=[]
        end_message_list_append = end_message_list.append

        self.process_files_core_info0=''
        self.process_files_core_info1=''
        self.process_files_core_info2='processing files...'

        self.process_files_core_perc_1=0
        self.process_files_core_perc_2=0

        self.process_files_result=('','')

        directories_to_check=set()
        directories_to_check_add = directories_to_check.add

        self_file_remove_callback_schedule = self.file_remove_callback_schedule
        self_group_remove_callback_schedule=self.group_remove_callback_schedule

        if action==DELETE:
            if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
                for group,items_dict in processed_items.items():
                    tuples_to_delete=set()
                    tuples_to_delete_add = tuples_to_delete.add

                    #self.process_files_core_info0 = f'size:{bytes_to_str(size)}'
                    self.process_files_core_info1 = f'group:{group}'

                    for item in items_dict.values():
                        kind,size,group, index_tuple = self_groups_tree_item_to_data[item]
                        (pathnr,path,file_name,ctime,dev,inode)=index_tuple

                        index_tuple_extended = pathnr,path,file_name,ctime,dev,inode,size

                        #tuples_to_delete_add(index_tuple)
                        tuples_to_delete_add(index_tuple_extended)

                        self.process_files_core_info2 = f'{path}{sep}{file_name}'

                        self.process_files_core_perc_1 = self.process_files_size_sum*100/self.process_files_total_size
                        self.process_files_core_perc_2 = self.process_files_counter*100/self.process_files_total

                        self.process_files_counter+=1
                        self.process_files_size_sum+=size

                        if erase_empty_dirs:
                            if path:
                                directories_to_check_add( tuple( [pathnr] + path.strip(sep).split(sep) ) )

                    dummy_size=''

                    if resmsg:=dude_core_delete_file_wrapper(dummy_size,group,tuples_to_delete,to_trash,self_file_remove_callback_schedule,self_group_remove_callback_schedule,True):
                        resmsg_str='\n'.join(resmsg)
                        l_error(resmsg_str)
                        end_message_list_append(resmsg_str)

                        if abort_on_error:
                            break
            else:
                for group_id,items_dict in processed_items.items():
                    tuples_to_delete=set()
                    tuples_to_delete_add = tuples_to_delete.add
                    size = self.hash_to_size[group_id]

                    self.process_files_core_info0 = f'size:{bytes_to_str(size)}'
                    self.process_files_core_info1 = f'group_id:{group_id}'

                    for item in items_dict.values():
                        index_tuple=self_groups_tree_item_to_data[item][3]
                        tuples_to_delete_add(index_tuple)
                        (pathnr,path,file_name,ctime,dev,inode)=index_tuple

                        self.process_files_core_info2 = f'{path}{sep}{file_name}'

                        self.process_files_core_perc_1 = self.process_files_size_sum*100/self.process_files_total_size
                        self.process_files_core_perc_2 = self.process_files_counter*100/self.process_files_total

                        self.process_files_counter+=1
                        self.process_files_size_sum+=size

                        if erase_empty_dirs:
                            if path:
                                directories_to_check_add( tuple( [pathnr] + path.strip(sep).split(sep) ) )

                    if resmsg:=dude_core_delete_file_wrapper(size,group_id,tuples_to_delete,to_trash,self_file_remove_callback_schedule,self_group_remove_callback_schedule):
                        resmsg_str='\n'.join(resmsg)
                        l_error(resmsg_str)
                        end_message_list_append(resmsg_str)

                        if abort_on_error:
                            break


            if erase_empty_dirs:

                directories_to_check_expanded=set()
                directories_to_check_expanded_add = directories_to_check_expanded.add

                for dir_tuple in directories_to_check:
                    elems = len(dir_tuple)-1
                    for i in range(elems):
                        combo_to_check = tuple(dir_tuple[0:2+i])
                        directories_to_check_expanded_add( combo_to_check )

                removed=[]
                removed_append=removed.append
                removal_func = send2trash if self.cfg_get_bool(CFG_SEND_TO_TRASH) else rmdir

                for dir_tuple in sorted(directories_to_check_expanded,key=len,reverse=True):
                    real_path = normpath(abspath(dude_core.scanned_paths[dir_tuple[0]] + sep + sep.join(dir_tuple[1:])))

                    info = self.empty_dirs_removal_single(real_path,removal_func)
                    if info:
                        removed_append(info)

                if removed:
                    final_info.extend(removed)

        elif action==SOFTLINK:
            do_rel_symlink = self.cfg_get_bool(CFG_KEY_REL_SYMLINKS)
            for group_id,items_dict in processed_items.items():
                self.process_files_core_perc_1 = self.process_files_size_sum*100/self.process_files_total_size
                self.process_files_core_perc_2 = self.process_files_counter*100/self.process_files_total

                self.process_files_counter+=1

                to_keep_item=remaining_items[group_id][0]

                index_tuple_ref=self_groups_tree_item_to_data[to_keep_item][3]
                size=self_groups_tree_item_to_data[to_keep_item][1]
                self.process_files_size_sum+=size

                self.process_files_core_info0 = f'size:{bytes_to_str(size)}'

                self.process_files_core_info1 = f'group_id:{group_id}'

                if resmsg:=dude_core_link_wrapper(SOFTLINK, do_rel_symlink, size,group_id, index_tuple_ref, [self_groups_tree_item_to_data[item][3] for item in items_dict.values() ],to_trash,self_file_remove_callback_schedule,self_group_remove_callback_schedule ):
                    l_error(resmsg)

                    end_message_list_append(resmsg)

                    if abort_on_error:
                        break

        elif action==WIN_LNK:
            for group_id,items_dict in processed_items.items():
                self.process_files_core_perc_1 = self.process_files_size_sum*100/self.process_files_total_size
                self.process_files_core_perc_2 = self.process_files_counter*100/self.process_files_total

                self.process_files_counter+=1

                to_keep_item=remaining_items[group_id][0]

                index_tuple_ref=self_groups_tree_item_to_data[to_keep_item][3]
                size=self_groups_tree_item_to_data[to_keep_item][1]
                self.process_files_size_sum+=size

                self.process_files_core_info0 = f'size:{bytes_to_str(size)}'
                self.process_files_core_info1 = f'group_id:{group_id}'

                if resmsg:=dude_core_link_wrapper(WIN_LNK, False, size,group_id, index_tuple_ref, [self_groups_tree_item_to_data[item][3] for item in items_dict.values() ],to_trash,self_file_remove_callback_schedule,self_group_remove_callback_schedule ):
                    l_error(resmsg)

                    end_message_list_append(resmsg)

                    if abort_on_error:
                        break

        elif action==HARDLINK:
            for group_id,items_dict in processed_items.items():
                self.process_files_core_perc_1 = self.process_files_size_sum*100/self.process_files_total_size
                self.process_files_core_perc_2 = self.process_files_counter*100/self.process_files_total

                self.process_files_counter+=1

                ref_item=items_dict[0]
                index_tuple_ref=self_groups_tree_item_to_data[ref_item][3]
                size=self_groups_tree_item_to_data[ref_item][1]
                self.process_files_size_sum+=size

                self.process_files_core_info0 = f'size:{bytes_to_str(size)}'
                self.process_files_core_info1 = f'group_id:{group_id}'

                if resmsg:=dude_core_link_wrapper(HARDLINK, False, size,group_id, index_tuple_ref, [self_groups_tree_item_to_data[item][3] for index,item in items_dict.items() if index!=0 ],to_trash,self_file_remove_callback_schedule,self_group_remove_callback_schedule ):
                    l_error(resmsg)

                    end_message_list_append(resmsg)

                    if abort_on_error:
                        break

        self.process_files_result=(end_message_list,final_info)
        sys_exit()

    @logwrapper
    def get_this_or_existing_parent(self,path):
        if path:
            if path_exists(path):
                return path

            return self.get_this_or_existing_parent(Path(path).parent.absolute())

        return None

    @block_and_log
    def process_files(self,action,processed_items,scope_title):
        tree=self.sel_tree

        if not processed_items:
            self.get_info_dialog_on_main().show(STR('No Files Marked For Processing !'),STR('Scope: ') + scope_title + '\n\n' + STR('Mark files first.'))
            return

        l_info('process_files: %s',action)
        l_info('Scope: %s',scope_title)

        #############################################
        #check remainings

        #remaining_items dla wszystkich (moze byc akcja z folderu)
        #istotna kolejnosc

        self.status(STR('checking remaining items...'))
        remaining_items={}

        self_tagged = self.tagged
        self_tree_children_sub = self.tree_children_sub

        org_sel_group_id = self.sel_group_id

        for group_id in processed_items:
            remaining_items[group_id]=dict(enumerate([item for item in self_tree_children_sub[group_id] if item not in self_tagged]))
            #{index:item for index,item in enumerate( [item for item in self_tree_children_sub[group_id] if item not in self_tagged] ) }

        check=self.process_files_check_correctness(action,processed_items,remaining_items)

        if check == self.CHECK_ERR:
            self.status(STR('action aborted'))
            return

        if check!=self.CHECK_OK:
            self.get_info_dialog_on_main().show('INTERNAL ERROR 1 - aborting','got %s from process_files_check_correctness' % check)
            return

        if not processed_items:
            self.get_info_dialog_on_main().show('info',STR('No files left for processing.\nFix files selection.'))
            return

        l_warning('###########################################################################################')
        l_warning('action:%s',action)

        self.status('')
        if self.process_files_confirm(action,processed_items,remaining_items,scope_title):
            return

        #after confirmation
        check=self.process_files_check_correctness_last(action,processed_items,remaining_items)
        if check == self.CHECK_ERR:
            self.status(STR('action aborted'))
            return

        if check!=self.CHECK_OK:
            self.get_info_dialog_on_main().show('INTERNAL ERROR 2 - aborting','got %s process_files_check_correctness_last' % check)
            return

        #############################################
        #action
        l_info('tree: %s',tree)

        item_to_select=None

        processed_items_list = [item for group_id,index_dict in processed_items.items() for index,item in index_dict.items()]

        if tree==self.groups_tree:
            orglist=self.tree_children[self.groups_tree]

            item_to_select = self.sel_group_id

            self_my_next_dict_tree = self.my_next_dict[tree]
            while True:
                try:
                    item_to_select = self_my_next_dict_tree[item_to_select]
                except :
                    item_to_select = None

                if not item_to_select:
                    break

                if item_to_select not in processed_items_list:
                    break
        else:
            orglist=self.current_folder_items
            org_sel_item=self.sel_item
            try:
                org_sel_file = self.current_folder_items_dict[org_sel_item][0]

            except :
                org_sel_file=None

        self.process_files_total = len([item for group_id,items_dict in processed_items.items() for item in items_dict.values()])

        if self.operation_mode in (MODE_SIMILARITY,MODE_GPS):
            self_groups_tree_item_to_data = self.groups_tree_item_to_data
            #kind,size_item,group_item, (pathnr,path,file,ctime,dev,inode) = self_groups_tree_item_to_data[item] for index,item in items_dict.items()
            self.process_files_total_size = sum([self_groups_tree_item_to_data[item][1] for group,items_dict in processed_items.items() for item in items_dict.values()])
        else:
            self.process_files_total_size = sum([self.hash_to_size[group_id] for group_id,items_dict in processed_items.items() for item in items_dict.values()])

        self.process_files_total_size_str = bytes_to_str(self.process_files_total_size)

        dialog = self.get_progress_dialog_on_main()

        self.process_files_core_info='initial'

        dialog.lab_l1.configure(text=STR('Total space:'))
        dialog.lab_l2.configure(text=STR('Files number:'))

        dialog.progr1var.set(0)
        dialog.progr2var.set(0)

        dialog_progr1var_set = dialog.progr1var.set
        dialog_progr2var_set = dialog.progr2var.set

        run_processing_thread=Thread(target=lambda : self.process_files_core(action,processed_items,remaining_items) ,daemon=True)
        run_processing_thread_is_alive = run_processing_thread.is_alive
        run_processing_thread.start()

        wait_var=BooleanVar()
        wait_var_set = wait_var.set
        wait_var_set(False)
        wait_var_get = wait_var.get

        dialog.show(STR('Processing'),now=False)

        dialog_lab = dialog.lab

        dialog_lab_r1_configure = dialog.lab_r1.configure
        dialog_lab_r2_configure = dialog.lab_r2.configure

        self_main_after = self.main.after
        self_main_wait_variable = self.main.wait_variable

        dialog_update_lab_text = dialog.update_lab_text

        dialog_area_main_update = dialog.area_main.update

        def something_to_delete_check():
            while self.file_remove_callback_deque:
                size,group_id,index_tuple = self.file_remove_callback_deque.popleft()
                self.file_remove_callback(size,group_id,index_tuple)

            while self.group_remove_callback_deque:
                group_id = self.group_remove_callback_deque.popleft()
                self.group_remove_callback(group_id)

        #############################################
        while run_processing_thread_is_alive():
            dialog_update_lab_text(0,self.process_files_core_info0)
            dialog_update_lab_text(1,self.process_files_core_info1)
            dialog_update_lab_text(2, f'...{self.process_files_core_info2[-50:0]}')

            dialog_progr1var_set(self.process_files_core_perc_1)
            dialog_progr2var_set(self.process_files_core_perc_2)

            dialog_lab_r1_configure(text = f'{bytes_to_str(self.process_files_size_sum)} / {self.process_files_total_size_str}')
            dialog_lab_r2_configure(text = f'{self.process_files_counter} / {self.process_files_total}')

            self_main_after(100,lambda : wait_var_set(not wait_var_get()))
            self_main_wait_variable(wait_var)

            something_to_delete_check()

            dialog_area_main_update()

        something_to_delete_check()

        #############################################

        end_message_list,final_info = self.process_files_result

        run_processing_thread.join()

        dialog.hide(True)

        if end_message_list:
            self.get_text_info_dialog().show('Error','\n'.join(end_message_list))
            self.store_text_dialog_fields(self.text_info_dialog)

        if final_info:
            self.get_text_info_dialog().show(STR('Removed empty directories'),'\n'.join(final_info))
            self.store_text_dialog_fields(self.text_info_dialog)

        self.data_precalc()

        l_info('post-update %s',tree)

        self.selected[self.groups_tree]=None
        self.selected[self.folder_tree]=None

        tree.selection_remove(*tree.selection())

        if tree==self.groups_tree:
            newlist=self.tree_children[self.groups_tree]
            item_to_select = self.get_closest_in_groups(orglist,group_id,newlist)

            if self.sel_group_id:
                if tree.exists(self.sel_group_id):
                    item_to_select=self.sel_group_id

            if item_to_select:
                l_info('updating groups : %s',item_to_select)
                try:

                    self.selected[self.groups_tree] = item_to_select
                    self.groups_tree.focus(item_to_select)
                    self.groups_tree.focus_set()

                    self.groups_tree_sel_change(item_to_select)
                    self.groups_tree_see(item_to_select)
                except :
                    self.initial_focus()
            else:
                self.initial_focus()
        else:
            if parent := self.get_this_or_existing_parent(self.sel_path_full):
                l_info('updating folder %s:',parent)

                if self.tree_folder_update(parent):
                    newlist=self.current_folder_items

                    try:
                        item_to_select = self.get_closest_in_folder(orglist,org_sel_item,org_sel_file,newlist)
                    except :
                        item_to_select = None

                    if item_to_select:
                        try:
                            self.folder_tree.focus_set()
                            self.folder_tree.focus(item_to_select)
                            self.folder_tree_sel_change(item_to_select)
                            self.folder_tree_see(item_to_select)
                            self.folder_tree.update()

                        except :
                            self.initial_focus()
            else:
                self.initial_focus()

        self.calc_mark_stats_groups()

        self.find_result=()

    @logwrapper
    def csv_save(self):
        if csv_file := asksaveasfilename(parent=self.main,initialfile = 'DUDE_scan.csv',defaultextension=".csv",filetypes=[("All Files","*.*"),("CSV Files","*.csv")]):

            self.status('saving CSV file "%s" ...' % str(csv_file))
            dude_core.write_csv(str(csv_file))
            self.status('CSV file saved: "%s"' % str(csv_file))

    @logwrapper
    def cache_clean(self):
        from shutil import rmtree
        try:
            rmtree(CACHE_DIR)
        except Exception as e:
            l_error(e)

    @logwrapper
    def clip_copy_full_path_with_file(self):
        if self.sel_path_full and self.sel_file:
            self.clip_copy(path_join(self.sel_path_full,self.sel_file))
        elif self.sel_group_id:
            self.clip_copy(self.sel_group_id)

    @logwrapper
    def clip_copy_full(self):
        if self.sel_path_full:
            self.clip_copy(self.sel_path_full)
        elif self.sel_group_id:
            self.clip_copy(self.sel_group_id)

    @logwrapper
    def clip_copy_file(self):
        if self.sel_file:
            self.clip_copy(self.sel_file)
        elif self.sel_group_id:
            self.clip_copy(self.sel_group_id)

    @logwrapper
    def clip_copy(self,what):
        self.main.clipboard_clear()
        self.main.clipboard_append(what)
        self.status(STR('Copied to clipboard:') +  ' "' + str(what) + '"')

    @block
    def enter_dir(self,fullpath,sel):
        self.main.update() #konieczne !, nie wchodzi akcja z menu,

        if self.find_tree==self.folder_tree:
            self.find_result=()

        if self.tree_folder_update(fullpath):
            children=self.current_folder_items

            res_list=[nodeid for nodeid in children if self.current_folder_items_dict[nodeid][0]==sel]

            if res_list:
                item=res_list[0]
                self.semi_selection(self.folder_tree,item)
                self.folder_tree_sel_change(item)
                self.folder_tree_see(item)

            elif children:
                item=children[0]
                self.folder_tree.focus(item)
                self.semi_selection(self.folder_tree,item)
                self.sel_file = self.groups_tree_item_to_data[item][3][2]
                self.folder_tree_sel_change(item)

    def double_left_button(self,event):
        if not self.block_processing_stack:
            tree=event.widget
            if tree.identify("region", event.x, event.y) != 'heading':
                if item:=tree.identify('item',event.x,event.y):
                    self.main.after_idle(lambda : self.tree_action())

        return "break"

    @logwrapper
    def tree_action(self,alt_pressed=False):
        if alt_pressed:
            self.open_folder()
        elif self.sel_kind == self.UPDIR:
            head,tail=path_split(self.sel_path_full)
            self.enter_dir(normpath(str(Path(self.sel_path_full).parent.absolute())),tail)
        elif self.sel_kind in (self.DIR,self.DIRLINK):
            self.enter_dir(self.sel_path_full+self.sel_file if self.sel_path_full=='/' else sep.join([self.sel_path_full,self.sel_file]),'..' )
        elif self.sel_kind!=self.HASH_GROUP:
            self.open_file()

    def system_wrapper(self,to_open):
        try:
            if windows:
                self.status(f'opening: {to_open}')
                startfile(to_open)
            else:
                command=["xdg-open",to_open]
                command_string=' '.join(command)
                self.status(f'executing: "{command_string}"')
                Popen(command,start_new_session=True,env=ENV)
        except Exception as e:
            l_error(f'system_wrapper error:{e}')
            self.status(f'error: {e}')

    @logwrapper
    def open_folder(self):
        tree=self.sel_tree

        params=[]
        if tree.set(self.sel_item,'kind')==self.HASH_GROUP:
            self.status(STR('Opening folders(s)'))
            for item in self.tree_children_sub[self.sel_item]:
                pathnr=int(tree.set(item,'pathnr'))
                item_path=tree.set(item,'path')
                params.append(dude_core.scanned_paths[int(pathnr)]+item_path)
        elif self.sel_path_full:
            self.status(f'Opening: {self.sel_path_full}')
            params.append(self.sel_path_full)
        else:
            return

        if wrapper:=self.cfg_get(CFG_KEY_WRAPPER_FOLDERS):

            params_num = self.cfg_get(CFG_KEY_WRAPPER_FOLDERS_PARAMS)

            num = 1024 if params_num=='all' else int(params_num)
            run_command = lambda : Popen([wrapper,*params[:num]])
        elif windows:
            run_command = lambda : startfile(params[0])
        else:
            run_command = lambda : Popen(["xdg-open",params[0]],start_new_session=True,env=ENV)

        Thread(target=run_command,daemon=True).start()

    @logwrapper
    def open_file(self):
        if self.sel_path_full and self.sel_file:
            file_to_open = sep.join([self.sel_path_full,self.sel_file])

            if wrapper:=self.cfg_get(CFG_KEY_WRAPPER_FILE) and self.sel_kind in (self.FILE,self.LINK,self.SINGLE,self.SINGLEHARDLINKED):
                self.status('opening: %s' % file_to_open)
                run_command = lambda : Popen([wrapper,file_to_open])
            elif windows:
                self.status('opening: %s' % file_to_open)
                run_command = lambda : startfile(file_to_open)
            else:
                self.status('executing: xdg-open "%s"' % file_to_open)
                run_command = lambda : Popen(["xdg-open",file_to_open],start_new_session=True,env=ENV)

            Thread(target=run_command,daemon=True).start()

    @logwrapper
    def show_log(self):
        self.system_wrapper(log)

    @logwrapper
    def show_logs_dir(self):
        self.system_wrapper(LOG_DIR)

    @logwrapper
    def show_homepage(self):
        self.system_wrapper(HOMEPAGE)


def bind_app_globals(namespace):
    globals().update(namespace)
