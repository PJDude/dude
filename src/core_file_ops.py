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

class DudeCoreFileOpsMixin:
    def rename_file(self,src,dest,l_info):
        l_info('renaming file:%s->%s',src,dest)
        try:
            os_rename(src,dest)
            return False
        except Exception as e:
            self.log.error(e)
            return 'Rename error:' + str(e)

    def delete_file(self,file_name,l_info):
        l_info(f'deleting file:{file_name}')
        try:
            os_remove(file_name)
            return False
        except Exception as e:
            self.log.error(e)
            return f'Deletion error:{e}'

    def delete_file_to_trash(self,file_name,l_info):
        from send2trash import send2trash

        l_info(f'deleting file to trash:{file_name}')
        try:
            send2trash(file_name)
            return False
        except Exception as e:
            self.log.error(e)
            return f'send2trash error:{e}'

    def do_soft_link(self,src,dest,relative,l_info):
        l_info('soft-linking %s<-%s (relative:%s)',src,dest,relative)
        try:
            if relative:
                dest_dir = dirname(dest)
                src_rel = relpath(src, dest_dir)
                symlink(normpath(src_rel),normpath(dest))
            else:
                symlink(src,dest)
            return False
        except Exception as e:
            self.log.error(e)
            return 'Error on soft linking:%s' % e

    def do_win_lnk_link(self,src,dest,l_info):
        from subprocess import run as subprocess_run

        l_info('win-lnk-linking %s<-%s',src,dest)
        try:
            powershell_cmd = f'$ol=(New-Object -ComObject WScript.Shell).CreateShortcut("{dest}")\n\r$ol.TargetPath="{src}"\n\r$ol.Save()'
            l_info(f'{powershell_cmd=}')

            res = subprocess_run(["powershell", "-Command", powershell_cmd], capture_output=True,creationflags=CREATE_NO_WINDOW)

            if res.returncode != 0:
                return f"Error on win lnk code: {res.returncode} error: {res.stderr}"

        except Exception as e:
            self.log.error(e)
            return 'Error on win lnk linking:%s' % e

    def do_hard_link(self,src,dest,l_info):
        l_info('hard-linking %s<-%s',src,dest)
        try:
            link(normpath(src),normpath(dest))
            return False
        except Exception as e:
            self.log.error(e)
            return 'Error on hard linking:%s' % e

    def remove_from_data_pool(self,size,crc,index_tuple_list,file_callback=None,crc_callback=None,operation_mode=MODE_CRC):
        self.log.info('remove_from_data_pool size:%s crc:%s tuples:%s',size,crc,index_tuple_list)

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            self_files_of_images_groups=self.files_of_images_groups
            if crc in self_files_of_images_groups:
                for pathnr,path,file,ctime,dev,inode,size_file in list(self_files_of_images_groups[crc]):
                    for index_tuple in index_tuple_list:
                        try:
                            self_files_of_images_groups[crc].remove(index_tuple)
                            file_callback(size_file,crc,index_tuple)

                        except Exception as e:
                            self.log.error('  %s',e)
                            self.log.error('  index_tuple: %s',index_tuple)
                            self.log.error('  self.files_of_images_groups[%s]:%s',crc,self_files_of_images_groups[crc])
                else:
                    self.log.warning('remove_from_data_pool - crc already removed')

                self.check_group_pool_and_prune(crc,crc_callback)
            else:
                self.log.warning('remove_from_data_pool - size already removed')
        else:
            if size in self.files_of_size_of_crc:
                if crc in self.files_of_size_of_crc[size]:
                    for index_tuple in index_tuple_list:
                        try:
                            self.files_of_size_of_crc[size][crc].remove(index_tuple)
                            file_callback(size,crc,index_tuple)

                        except Exception as e:
                            self.log.error('  %s',e)
                            self.log.error('  index_tuple: %s',index_tuple)
                            self.log.error('  self.files_of_size_of_crc[%s][%s]:%s',size,crc,self.files_of_size_of_crc[size][crc])
                else:
                    self.log.warning('remove_from_data_pool - crc already removed')

                self.check_crc_pool_and_prune(size,crc_callback)
            else:
                self.log.warning('remove_from_data_pool - size already removed')

    def hide_group_core(self,size,crc,index_tuple_set,file_callback,crc_callback,operation_mode):
        #print("hide_group_core:",size,crc,index_tuple_set,operation_mode)

        messages=set()
        messages_add = messages.add

        index_tuples_list_done=[]
        l_info = self.log.info
        self_get_full_path_scanned = self.get_full_path_scanned

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            pool = self.files_of_images_groups[crc]
        else:
            pool = self.files_of_size_of_crc[size][crc]

        index_tuples_list_done_append = index_tuples_list_done.append

        for index_tuple in index_tuple_set:
            if operation_mode in (MODE_SIMILARITY,MODE_GPS):
                (pathnr,path,file_name,ctime,dev,inode,size)=index_tuple
            else:
                (pathnr,path,file_name,ctime,dev,inode)=index_tuple

            full_file_path=self_get_full_path_scanned(pathnr,path,file_name)

            if index_tuple in pool:
                index_tuples_list_done_append(index_tuple)
            else:
                messages_add('%s, hide_group_core - Internal Data Inconsistency:%s / %s' % (operation_mode,full_file_path,str(index_tuple)) )

        self.remove_from_data_pool(size,crc,index_tuples_list_done,file_callback,crc_callback,operation_mode)

        return messages

    def delete_file_wrapper(self,size,crc,index_tuple_set,to_trash,file_callback,crc_callback,operation_mode=MODE_CRC):
        messages=set()
        messages_add = messages.add

        index_tuples_list_done=[]
        l_info = self.log.info
        self_get_full_path_scanned = self.get_full_path_scanned

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            pool = self.files_of_images_groups[crc]
        else:
            pool = self.files_of_size_of_crc[size][crc]

        index_tuples_list_done_append = index_tuples_list_done.append

        delete_command = self.delete_file_to_trash if to_trash else self.delete_file

        #print(f'{pool=}')
        for index_tuple in index_tuple_set:
            if operation_mode in (MODE_SIMILARITY,MODE_GPS):
                (pathnr,path,file_name,ctime,dev,inode,size)=index_tuple
            else:
                (pathnr,path,file_name,ctime,dev,inode)=index_tuple

            full_file_path=self_get_full_path_scanned(pathnr,path,file_name)

            #print(f'{index_tuple=}')
            if index_tuple in pool:

                if message:=delete_command(full_file_path,l_info):
                    messages_add(message)
                else:
                    index_tuples_list_done_append(index_tuple)
            else:
                messages_add('%s, delete_file_wrapper - Internal Data Inconsistency:%s / %s' % (operation_mode,full_file_path,str(index_tuple)) )

        self.remove_from_data_pool(size,crc,index_tuples_list_done,file_callback,crc_callback,operation_mode)

        return messages

    def link_wrapper(self,\
            kind,relative,size,crc,\
            index_tuple_ref,index_tuple_list,to_trash,file_callback,crc_callback,operation_mode=MODE_CRC):

        l_info = self.log.info
        delete_command = self.delete_file_to_trash if to_trash else self.delete_file

        l_info('link_wrapper:%s,%s,%s,%s,%s,%s',kind,relative,size,crc,index_tuple_ref,index_tuple_list)

        (path_nr_keep,path_keep,file_keep,ctime_keep,dev_keep,inode_keep)=index_tuple_ref

        self_get_full_path_scanned = self.get_full_path_scanned

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            print('imposible1')
            pool = self.files_of_images_groups[crc]
        else:
            pool = self.files_of_size_of_crc[size][crc]


        self_rename_file = self.rename_file

        full_file_path_keep=self_get_full_path_scanned(path_nr_keep,path_keep,file_keep)

        link_command = (lambda p : self.do_soft_link(full_file_path_keep,p,relative,l_info)) if kind==SOFTLINK else (lambda p : self.do_win_lnk_link(full_file_path_keep,str(p) + ".lnk",l_info)) if kind==WIN_LNK else (lambda p : self.do_hard_link(full_file_path_keep,p,l_info))

        if index_tuple_ref not in pool:
            return 'link_wrapper - Internal Data Inconsistency (1):%s / %s' % (full_file_path_keep,index_tuple_ref)

        res=[]
        tuples_to_remove = set()
        for index_tuple in index_tuple_list:
            (pathnr,path,file_name,ctime,dev,inode)=index_tuple
            full_file_path=self_get_full_path_scanned(pathnr,path,file_name)

            if index_tuple not in pool:
                res.append('link_wrapper - Internal Data Inconsistency (2):%s / %s' % (full_file_path,index_tuple))
                break

            temp_file='%s.dude_pre_delete_temp' % full_file_path

            rename_file_res1 = self_rename_file(full_file_path,temp_file,l_info)

            if rename_file_res1:
                res.append(rename_file_res1)
                break
            else:
                if linking_problem:=link_command(full_file_path):
                    rename_file_back_res = self_rename_file(temp_file,full_file_path,l_info)
                    res.append(("%s\n%s" % (linking_problem,rename_file_back_res)) if rename_file_back_res else ("%s" % linking_problem))
                    break

                if message:=delete_command(temp_file,l_info):
                    self.log.error(message)
                    res.append(message)
                    break

                tuples_to_remove.add(index_tuple)

                if kind==HARDLINK:
                    tuples_to_remove.add(index_tuple_ref)

        self.remove_from_data_pool(size,crc,tuples_to_remove,file_callback,crc_callback)

        l_info('link_wrapper done')

        if res:
            return '\n'.join(res)
        else:
            return ''


def bind_app_globals(namespace):
    globals().update(namespace)
