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

    def remove_cache_entries(self,dev_inode_set):
        if not dev_inode_set:
            return []

        dev_to_inodes={}
        for dev,inode in dev_inode_set:
            dev_to_inodes.setdefault(dev,set()).add(inode)

        errors=[]
        file_hash_cache_in_memory=getattr(self,'file_hash_cache',None)
        if isinstance(file_hash_cache_in_memory,dict):
            for dev,inodes in dev_to_inodes.items():
                file_hash_cache=file_hash_cache_in_memory.get(dev)
                if isinstance(file_hash_cache,dict):
                    for key in list(file_hash_cache):
                        if isinstance(key,tuple) and key and key[0] in inodes:
                            del file_hash_cache[key]

        for dev,inodes in dev_to_inodes.items():
            cache_file=sep.join([self.cache_dir,f'{dev}.dat'])
            try:
                with open(cache_file,'rb') as dat_file:
                    file_hash_cache=decode_file_hash_cache(ZstdDecompressor().decompress(dat_file.read()))
            except FileNotFoundError:
                pass
            except Exception as e:
                errors.append(f'file hash cache cleanup error for device {dev}: {e}')
            else:
                if not isinstance(file_hash_cache,dict):
                    errors.append(f'file hash cache cleanup error for device {dev}: invalid cache data')
                else:
                    keys_to_remove=[key for key in file_hash_cache if isinstance(key,tuple) and key and key[0] in inodes]
                    if keys_to_remove:
                        for key in keys_to_remove:
                            del file_hash_cache[key]
                        try:
                            with open(cache_file,'wb') as dat_file:
                                dat_file.write(ZstdCompressor(level=9,threads=-1).compress(encode_file_hash_cache(file_hash_cache)))
                        except Exception as e:
                            errors.append(f'file hash cache cleanup error for device {dev}: {e}')

        def remove_image_cache_entries(images_cache):
            if not isinstance(images_cache,dict):
                return False

            cache_changed=False
            for cache_name in ('hashes','gps','dimensions'):
                cache_data=images_cache.get(cache_name)
                if isinstance(cache_data,dict):
                    keys_to_remove=[
                        key for key in cache_data
                        if isinstance(key,tuple) and len(key)>=2 and (key[0],key[1]) in dev_inode_set
                    ]
                    for key in keys_to_remove:
                        del cache_data[key]
                        cache_changed=True
            return cache_changed

        images_cache_in_memory=getattr(self,'images_data_cache',None)
        if isinstance(images_cache_in_memory,dict):
            remove_image_cache_entries(images_cache_in_memory)

        image_cache_file=sep.join([self.cache_dir,'imagescache.dat'])
        try:
            with open(image_cache_file,'rb') as dat_file:
                images_cache=decode_images_data_cache(ZstdDecompressor().decompress(dat_file.read()))
        except FileNotFoundError:
            pass
        except Exception as e:
            errors.append(f'Image cache cleanup error: {e}')
        else:
            if not isinstance(images_cache,dict):
                errors.append('Image cache cleanup error: invalid cache data')
            else:
                if remove_image_cache_entries(images_cache):
                    try:
                        with open(image_cache_file,'wb') as dat_file:
                            dat_file.write(ZstdCompressor(level=9,threads=-1).compress(encode_images_data_cache(images_cache)))
                    except Exception as e:
                        errors.append(f'Image cache cleanup error: {e}')

        for error in errors:
            self.log.error(error)

        return errors

    def remove_from_data_pool(self,size,group_id,index_tuple_list,file_callback=None,group_callback=None,operation_mode=MODE_HASH):
        self.log.info('remove_from_data_pool size:%s group_id:%s tuples:%s',size,group_id,index_tuple_list)

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            self_files_of_images_groups=self.files_of_images_groups
            if group_id in self_files_of_images_groups:
                for pathnr,path,file,ctime,dev,inode,size_file in list(self_files_of_images_groups[group_id]):
                    for index_tuple in index_tuple_list:
                        try:
                            self_files_of_images_groups[group_id].remove(index_tuple)
                            file_callback(size_file,group_id,index_tuple)

                        except Exception as e:
                            self.log.error('  %s',e)
                            self.log.error('  index_tuple: %s',index_tuple)
                            self.log.error('  self.files_of_images_groups[%s]:%s',group_id,self_files_of_images_groups[group_id])
                else:
                    self.log.warning('remove_from_data_pool - group_id already removed')

                self.check_group_pool_and_prune(group_id,group_callback)
            else:
                self.log.warning('remove_from_data_pool - size already removed')
        else:
            if size in self.files_of_size_of_hash:
                if group_id in self.files_of_size_of_hash[size]:
                    for index_tuple in index_tuple_list:
                        try:
                            self.files_of_size_of_hash[size][group_id].remove(index_tuple)
                            file_callback(size,group_id,index_tuple)

                        except Exception as e:
                            self.log.error('  %s',e)
                            self.log.error('  index_tuple: %s',index_tuple)
                            self.log.error('  self.files_of_size_of_hash[%s][%s]:%s',size,group_id,self.files_of_size_of_hash[size][group_id])
                else:
                    self.log.warning('remove_from_data_pool - group_id already removed')

                self.check_hash_pool_and_prune(size,group_callback)
            else:
                self.log.warning('remove_from_data_pool - size already removed')

    def hide_group_core(self,size,group_id,index_tuple_set,file_callback,group_callback,operation_mode):
        #print("hide_group_core:",size,group_id,index_tuple_set,operation_mode)

        messages=set()
        messages_add = messages.add

        index_tuples_list_done=[]
        l_info = self.log.info
        self_get_full_path_scanned = self.get_full_path_scanned

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            pool = self.files_of_images_groups[group_id]
        else:
            pool = self.files_of_size_of_hash[size][group_id]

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

        self.remove_from_data_pool(size,group_id,index_tuples_list_done,file_callback,group_callback,operation_mode)

        return messages

    def delete_file_wrapper(self,size,group_id,index_tuple_set,to_trash,file_callback,group_callback,operation_mode=MODE_HASH):
        messages=set()
        messages_add = messages.add

        index_tuples_list_done=[]
        l_info = self.log.info
        self_get_full_path_scanned = self.get_full_path_scanned
        cache_entries_to_remove=set()

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            pool = self.files_of_images_groups[group_id]
        else:
            pool = self.files_of_size_of_hash[size][group_id]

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
                    cache_entries_to_remove.add((dev,inode))
            else:
                messages_add('%s, delete_file_wrapper - Internal Data Inconsistency:%s / %s' % (operation_mode,full_file_path,str(index_tuple)) )

        for error in self.remove_cache_entries(cache_entries_to_remove):
            messages_add(error)

        self.remove_from_data_pool(size,group_id,index_tuples_list_done,file_callback,group_callback,operation_mode)

        return messages

    def link_wrapper(self,\
            kind,relative,size,group_id,\
            index_tuple_ref,index_tuple_list,to_trash,file_callback,group_callback,operation_mode=MODE_HASH):

        l_info = self.log.info
        delete_command = self.delete_file_to_trash if to_trash else self.delete_file

        l_info('link_wrapper:%s,%s,%s,%s,%s,%s',kind,relative,size,group_id,index_tuple_ref,index_tuple_list)

        (path_nr_keep,path_keep,file_keep,ctime_keep,dev_keep,inode_keep)=index_tuple_ref

        self_get_full_path_scanned = self.get_full_path_scanned

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            print('imposible1')
            pool = self.files_of_images_groups[group_id]
        else:
            pool = self.files_of_size_of_hash[size][group_id]


        self_rename_file = self.rename_file

        full_file_path_keep=self_get_full_path_scanned(path_nr_keep,path_keep,file_keep)

        link_command = (lambda p : self.do_soft_link(full_file_path_keep,p,relative,l_info)) if kind==SOFTLINK else (lambda p : self.do_win_lnk_link(full_file_path_keep,str(p) + ".lnk",l_info)) if kind==WIN_LNK else (lambda p : self.do_hard_link(full_file_path_keep,p,l_info))

        if index_tuple_ref not in pool:
            return 'link_wrapper - Internal Data Inconsistency (1):%s / %s' % (full_file_path_keep,index_tuple_ref)

        res=[]
        tuples_to_remove = set()
        cache_entries_to_remove=set()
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
                cache_entries_to_remove.add((dev,inode))

                if kind==HARDLINK:
                    tuples_to_remove.add(index_tuple_ref)

        res.extend(self.remove_cache_entries(cache_entries_to_remove))
        self.remove_from_data_pool(size,group_id,tuples_to_remove,file_callback,group_callback)

        l_info('link_wrapper done')

        if res:
            return '\n'.join(res)
        else:
            return ''


def bind_app_globals(namespace):
    globals().update(namespace)
