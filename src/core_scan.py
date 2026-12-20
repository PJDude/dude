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

from core_base import *

class DudeCoreScanMixin:
    def handle_sigint(self):
        print("Received SIGINT signal")
        self.log.warning("Received SIGINT signal")
        self.abort()

    def get_full_path_to_scan(self,pathnr,path,file_name):
        return path_join(self.paths_to_scan[pathnr]+path,file_name)

    def get_full_path_scanned(self,pathnr,path,file_name):
        return path_join(self.scanned_paths[pathnr]+path,file_name)

    def set_paths_to_scan(self,paths):
        paths_len=len(paths)

        if self.windows:
            paths=[path.replace('/',chr(92)) + (chr(92) if path[-1]==':' else '') for path in paths ]

        abspaths=[normpath(abspath(path)) for path in paths]

        for path in abspaths:
            if not path_exists(path) or not path_isdir(path):
                return  path + '\n\nnot a directory'

        abspaths_osnorm=[self.name_func(path) for path in abspaths]

        apaths=list(zip(paths,abspaths_osnorm))

        for p_index1 in range(paths_len):
            for p_index2 in range(paths_len):
                if p_index1!=p_index2:
                    orgpath1,osnorm_path1=apaths[p_index1]
                    orgpath2,osnorm_path2=apaths[p_index2]
                    if osnorm_path2==osnorm_path1:
                        return  orgpath2 + '\n\nis equal to:\n\n' +  orgpath1 + '\n'

                    if osnorm_path1.startswith(osnorm_path2.rstrip(sep) + sep):
                        return  'subpaths selected:\n\n' +  orgpath1 + '\n' + orgpath2

        self.paths_to_scan=abspaths
        return False

    def set_exclude_masks(self,reg_exp,masks_list):
        self.reg_exp=reg_exp

        self.excl_fn = (lambda expr,string : search(expr,string)) if reg_exp else (lambda expr,string : fnmatch(string,expr))

        teststring='abc'
        for exclmask in masks_list:
            if '|' in exclmask:
                return f"mask:'{exclmask}' - character:'|' not allowed."
            try:
                self.excl_fn(exclmask,teststring)
            except Exception as e:
                return "Expression: '" + exclmask + "'\nERROR:" + str(e)

        self.exclude_list=masks_list
        return False

    def abort(self):
        self.abort_action=True

    def scan(self,operation_mode,file_min_size_int=0,file_max_size_int=0,include_hidden=False):
        from PIL.Image import open as image_open

        #workaround for:
        #ERROR opening file: ...  error: Image size (200540160 pixels) exceeds limit of 178956970 pixels, could be decompression bomb DOS attack..
        #from PIL import Image
        #Image.MAX_IMAGE_PIXELS = None

        self.log.info('')
        self.log.info('SCANNING')
        self.log.info('paths to scan: %s',' '.join(self.paths_to_scan))
        self.log.info('exclude_reg_exp: %s',self.reg_exp)
        self.log.info('exclude_list: %s',' '.join(self.exclude_list))

        self.info_path_nr=0
        self.info_path_to_scan=''

        self.abort_action=False

        path_nr=0
        self.info_counter=0
        self.info_counter_images=0
        self.info_size_sum=0
        self.info_size_sum_images=0
        self.sum_size=0
        #self.sum_size_images=0

        self.info_size_done_perc=0
        self.info_files_done_perc=0

        self_scan_results_by_size=self.scan_results_by_size
        self.operation_mode = operation_mode

        self_scan_results_images = self.scan_results_images = set()
        self_scan_results_image_to_gps = self.scan_results_image_to_gps = {}

        use_min_size = bool(file_min_size_int!=0)
        use_max_size = bool(file_max_size_int!=0)
        use_size = use_min_size or use_max_size

        is_hidden_loc=is_hidden
        #############################################################################################
        if operation_mode in (MODE_SIMILARITY,MODE_GPS):

            supported_extensions = IMAGES_EXTENSIONS

            self_log_skipped = self.log_skipped

            self_exclude_list=self.exclude_list
            any_exclude_list = bool(self_exclude_list)
            self_excl_fn=self.excl_fn


            self_log_info=self.log.info
            skipping_action = lambda *args : self_log_info(*args) if self_log_skipped else None

            self_scan_results_images_add = self_scan_results_images.add

            sum_size = 0
            #sum_size_images = 0
            for path_to_scan in self.paths_to_scan:
                self.info_path_to_scan=path_to_scan
                self.info_path_nr=path_nr

                if self.scan_update_info_path_nr:
                    self.scan_update_info_path_nr()

                loop_list=[]
                loop_list_append=loop_list.append
                loop_list_append(path_to_scan)

                loop_list_pop=loop_list.pop

                while loop_list:
                    path = loop_list_pop()
                    self.info_line=path

                    ##############################################
                    try:
                        with scandir(path) as res:
                            folder_size=0
                            folder_size_images=0
                            folder_counter=0
                            folder_counter_images=0

                            for entry in res:
                                if self.abort_action:
                                    break

                                if entry.is_symlink() :
                                    skipping_action('skippping link: %s / %s',path,entry.name)
                                else:
                                    fullpath=path_join(path,entry.name)
                                    if not include_hidden and is_hidden_loc(fullpath):
                                        skipping_action('skipping hidden Mask:%s',fullpath)
                                        continue

                                    if any_exclude_list:
                                        if any({self_excl_fn(expr,fullpath) for expr in self_exclude_list}):
                                            skipping_action('skipping by Exclude Mask:%s',fullpath)
                                            continue

                                    if entry.is_dir():
                                        loop_list_append(fullpath)
                                    elif entry.is_file():
                                        try:
                                            stat_res = stat(entry)
                                        except Exception as e:
                                            skipping_action('scandir(stat):%s error:%s',entry.name,e )
                                        else:
                                            nlink = stat_res.st_nlink
                                            if nlink>1:
                                                skipping_action('scan skipp - hardlinks %s - %s,%s,%s',nlink,path_nr,path,entry.name)
                                            else:
                                                #entry.name
                                                extension = Path(entry).suffix
                                                #print('extension:',extension,entry.name)

                                                if size:=stat_res.st_size:
                                                    folder_size+=size
                                                    #https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html
                                                    sum_size+=size

                                                    if use_size:
                                                        if use_min_size:
                                                            if size<file_min_size_int:
                                                                skipping_action(f'size<min {size},{file_min_size_int},{path},{entry.name}' )
                                                                continue
                                                        if use_max_size:
                                                            if size>file_max_size_int:
                                                                skipping_action(f'size>max {size},{file_max_size_int},{path},{entry.name}' )
                                                                continue

                                                    if extension.lower() in supported_extensions:
                                                        #sum_size_images+=size
                                                        folder_counter_images+=1
                                                        folder_size_images+=size
                                                        subpath=path.replace(path_to_scan,'')
                                                        self_scan_results_images_add( (path_nr,subpath,entry.name,stat_res.st_mtime_ns,stat_res.st_ctime_ns,stat_res.st_dev,stat_res.st_ino,size) )

                                        folder_counter+=1
                                    else:
                                        skipping_action('skipping another:%s',path)

                            self.info_size_sum+=folder_size
                            self.info_size_sum_images+=folder_size_images

                            self.info_counter+=folder_counter
                            self.info_counter_images+=folder_counter_images

                    except Exception as e:
                        skipping_action('scandir %s: error:%s',path,e)

                    ##############################################

                    if self.abort_action:
                        break

                path_nr+=1
                if self.abort_action:
                    break

            #print(f'{self_scan_results_images=}')
            self.sum_size = sum_size
            #self.sum_size_images = sum_size_images

            self.devs=tuple(list({dev for pathnr,path,file_name,mtime,ctime,dev,inode,size in self_scan_results_images}))

            sys_exit() #thread

            #return True
            #############################################################################################
        else:
            self_scan_results_by_size.clear()

            self_log_skipped = self.log_skipped
            self_log_error=self.log.error

            self_exclude_list=self.exclude_list
            any_exclude_list = bool(self_exclude_list)
            self_excl_fn=self.excl_fn

            self_log_info=self.log.info
            skipping_action = lambda *args : self_log_info(*args) if self_log_skipped else None

            for path_to_scan in self.paths_to_scan:
                self.info_path_to_scan=path_to_scan
                self.info_path_nr=path_nr

                if self.scan_update_info_path_nr:
                    self.scan_update_info_path_nr()

                loop_list=[]
                loop_list_append=loop_list.append
                loop_list_append(path_to_scan)

                loop_list_pop=loop_list.pop

                while loop_list:
                    path = loop_list_pop()
                    self.info_line=path

                    ##############################################
                    try:
                        with scandir(path) as res:
                            folder_size=0
                            folder_counter=0

                            for entry in res:
                                if self.abort_action:
                                    break

                                if entry.is_symlink() :
                                    skipping_action('skippping link: %s / %s',path,entry.name)
                                else:
                                    fullpath=path_join(path,entry.name)
                                    if not include_hidden and is_hidden_loc(fullpath):
                                        skipping_action('skipping hidden Mask:%s',fullpath)
                                        continue

                                    if any_exclude_list:
                                        if any({self_excl_fn(expr,fullpath) for expr in self_exclude_list}):
                                            skipping_action('skipping by Exclude Mask:%s',fullpath)
                                            continue

                                    if entry.is_dir():
                                        loop_list_append(fullpath)
                                    elif entry.is_file():
                                        try:
                                            stat_res = stat(entry)
                                        except Exception as e:
                                            skipping_action('scandir(stat):%s error:%s',entry.name,e )
                                        else:
                                            nlink = stat_res.st_nlink
                                            if nlink>1:
                                                skipping_action('scan skipp - hardlinks %s - %s,%s,%s',nlink,path_nr,path,entry.name)
                                            else:
                                                if size:=stat_res.st_size:
                                                    folder_size+=size

                                                    if use_size:
                                                        if use_min_size:
                                                            if size<file_min_size_int:
                                                                skipping_action(f'size<min {size},{file_min_size_int},{path},{entry.name}' )
                                                                continue
                                                        if use_max_size:
                                                            if size>file_max_size_int:
                                                                skipping_action(f'size>max {size},{file_max_size_int},{path},{entry.name}' )
                                                                continue
                                                    subpath=path.replace(path_to_scan,'')
                                                    self_scan_results_by_size[size].add( (path_nr,subpath,entry.name,stat_res.st_mtime_ns,stat_res.st_ctime_ns,stat_res.st_dev,stat_res.st_ino) )

                                        folder_counter+=1
                                    else:
                                        skipping_action('skipping another:%s',path)

                            self.info_size_sum+=folder_size
                            self.info_counter+=folder_counter

                    except Exception as e:
                        skipping_action('scandir %s: error:%s',path,e)

                    ##############################################

                    if self.abort_action:
                        break

                path_nr+=1
                if self.abort_action:
                    break

            if self.abort_action:
                self.reset()
                sys_exit() #thread
                #return False

            self.devs=list({dev for size,data in self_scan_results_by_size.items() for pathnr,path,file_name,mtime,ctime,dev,inode in data})

            ######################################################################
            #inodes collision detection
            self.info='Inode collision detection'
            known_dev_inodes=defaultdict(int)
            for size,data in self_scan_results_by_size.items():
                for pathnr,path,file_name,mtime,ctime,dev,inode in data:
                    index=(dev,inode)
                    known_dev_inodes[index]+=1

            blacklisted_inodes = {index for index in known_dev_inodes if known_dev_inodes[index]>1}

            #self_scan_results_by_size = self.scan_results_by_size
            for size in list(self_scan_results_by_size):
                for pathnr,path,file_name,mtime,ctime,dev,inode in list(self_scan_results_by_size[size]):
                    index=(dev,inode)
                    if index in blacklisted_inodes:
                        this_index=(pathnr,path,file_name,mtime,ctime,dev,inode)
                        self.log.warning('ignoring conflicting inode entry: %s',this_index)
                        self_scan_results_by_size[size].remove(this_index)

            ######################################################################
            sum_size = 0
            for size in list(self_scan_results_by_size):
                quant=len(self_scan_results_by_size[size])
                if quant==1 :
                    del self_scan_results_by_size[size]
                else:
                    sum_size += quant*size

            self.sum_size = sum_size
            ######################################################################

            sys_exit() #thread


def bind_app_globals(namespace):
    globals().update(namespace)
