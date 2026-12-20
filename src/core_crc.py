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

class DudeCoreCrcMixin:
    def crc_cache_read(self):
        self.info='Reading cache ...'
        self.crc_cache={}
        self_crc_cache=self.crc_cache
        for dev in self.devs:
            self_crc_cache_int_dev = self_crc_cache[dev]={}

            self.log.info('reading cache:%s:device:%s',self.cache_dir,dev)
            try:
                with open(sep.join([self.cache_dir,f'{dev}.dat']), "rb") as dat_file:
                    self.crc_cache[dev] = loads(ZstdDecompressor().decompress(dat_file.read()))
            except Exception as e1:
                self.log.warning(e1)
            else:
                self.log.info(f'cache loaded for dev: {dev}')
        self.info=''

    def crc_cache_write(self):
        self.info='Writing cache ...'

        Path(self.cache_dir).mkdir(parents=True,exist_ok=True)

        for (dev,val_dict) in self.crc_cache.items():
            try:
                self.log.info(f'writing cache for dev: {dev}')
                with open(sep.join([self.cache_dir,f'{dev}.dat']), "wb") as dat_file:
                    dat_file.write(ZstdCompressor(level=9,threads=-1).compress(dumps(val_dict)))
                    self.log.info(f'writing cache for dev: {dev} done.')
            except Exception as e:
                self.log.error(f'writing cache for dev: {dev} error: {e}.')

        del self.crc_cache

        self.info=''

    def crc_calc(self):
        self.crc_cache_read()

        self.scanned_paths=self.paths_to_scan.copy()

        self.info_size_done=0
        self.info_files_done=0

        self.abort_action=False
        self.can_abort=True

        self.info_found_groups=0
        self.info_found_folders=0
        self.info_found_dupe_space=0
        self.info_speed=0

        self_scan_results_by_size = self.scan_results_by_size

        self.info_total = len([ 1 for size in self_scan_results_by_size for pathnr,path,file_name,mtime,ctime,dev,inode in self_scan_results_by_size[size] ])

        start = time()

        crc_core={}
        self.log.info('creating crc cores')
        for dev in self.devs:
            self.log.info('...%s',dev)
            crc_core[dev]=CRCThreadedCalc(self.log)

        scan_results_sizes = list(self_scan_results_by_size)

        #########################################################################################################

        scan_results_sizes.sort(reverse=True)
        #########################################################################################################

        self.info="Preparing optimal calculation order ..."
        folders_by_biggest_files_in_order=[]
        folders_by_biggest_files_in_order_append = folders_by_biggest_files_in_order.append
        folders_by_biggest_files_in_order_set=set()
        folders_by_biggest_files_in_order_set_add = folders_by_biggest_files_in_order_set.add
        folder_to_sizes=defaultdict(set)

        for size in scan_results_sizes:
            for pathnr,path,_,_,_,_,_ in self_scan_results_by_size[size]:
                index = (pathnr,path)
                folder_to_sizes[index].add(size)
                if index not in folders_by_biggest_files_in_order_set:
                    folders_by_biggest_files_in_order_append(index)
                    folders_by_biggest_files_in_order_set_add(index)

        folders_by_biggest_files_in_order_set.clear()

        best_sizes=[]
        best_sizes_append = best_sizes.append
        best_sizes_set=set()
        best_sizes_set_add = best_sizes_set.add

        for index in folders_by_biggest_files_in_order:
            for size in sorted(folder_to_sizes[index],reverse=True):
                if size not in best_sizes_set:
                    best_sizes_append(size)
                    best_sizes_set_add(size)

        best_sizes_set.clear()
        folder_to_sizes.clear()

        #########################################################################################################

        self.info="Initializing data structures ..."
        #strange initialization affecting tree order and cleaning time ....
        for size in scan_results_sizes:
            self.files_of_size_of_crc[size]=defaultdict(set)

        sto_by_self_sum_size = 100.0/self.sum_size if self.sum_size else 0.0
        sto_by_self_info_total = 100.0/self.info_total if self.info_total else 0.0

        #########################################################################################################

        self.info="Using cached CRC data ..."
        self.log.info('using cache')

        for size in best_sizes:
            if self.abort_action:
                break

            for pathnr,path,file_name,mtime,ctime,dev,inode in self_scan_results_by_size[size]:
                if self.abort_action:
                    break

                self_crc_cache_dev=self.crc_cache[dev]

                cache_key=(inode,mtime)
                self_files_of_size_of_crc_size=self.files_of_size_of_crc[size]

                if cache_key in self_crc_cache_dev:
                    if crc:=self_crc_cache_dev[cache_key]:
                        self.info_size_done+=size
                        self.info_files_done+=1

                        index_tuple=(pathnr,path,file_name,ctime,dev,inode)
                        self_files_of_size_of_crc_size[crc].add( index_tuple )

                        self.info_size_done_perc = sto_by_self_sum_size*self.info_size_done
                        self.info_files_done_perc = sto_by_self_info_total*self.info_files_done

                        continue

                fullpath=self.get_full_path_to_scan(pathnr,path,file_name)

                crc_core[dev].data_dict[(size,fullpath)]=(pathnr,path,file_name,mtime,ctime,inode)

        self.info=''
        self.log.info('using cache done.')
        #########################################################################################################
        self_scan_results_by_size.clear()

        size_done_cached = self.info_size_done
        files_done_cached = self.info_files_done

        measures_pool=[]

        last_time_info_update=0
        last_time_results_check = 0
        last_time_threads_check = 0

        prev_line_info={}
        prev_line_show_same_max={}

        for dev in self.devs:
            prev_line_info[dev]=''
            prev_line_show_same_max[dev]=0

        thread_pool_need_checking=True
        alive_threads=0

        max_threads = cpu_count()
        self_devs=self.devs

        self_files_of_size_of_crc = self.files_of_size_of_crc
        self_files_of_size_of_crc_items = self.files_of_size_of_crc_items

        while True:
            ########################################################################
            #propagate abort
            if self.abort_action:
                for dev in self_devs:
                    if crc_core[dev].thread_is_alive():
                        crc_core[dev].abort()

            # threads starting/finishing
            alive_threads=len({dev for dev in self_devs if crc_core[dev].thread_is_alive()})

            no_thread_started=True
            if thread_pool_need_checking:
                if alive_threads<max_threads:
                    for dev in self_devs:
                        crc_core_dev = crc_core[dev]
                        if not crc_core_dev.started and not crc_core_dev.thread_is_alive():
                            crc_core_dev.start()
                            no_thread_started=False
                            break

                all_started=True
                for dev in self_devs:
                    if not crc_core[dev].started:
                        all_started=False
                        break
                if all_started:
                    thread_pool_need_checking=False

            ########################################################################
            # info
            now=time()
            if not self.abort_action and now-last_time_info_update>0.15:
                last_time_info_update=now

                #######################################################
                #sums info
                self.info_size_done = size_done_cached + sum([crc_core[dev].size_done + crc_core[dev].progress_info for dev in self_devs])
                self.info_size_done_perc = sto_by_self_sum_size*self.info_size_done

                self.info_files_done = files_done_cached + sum([crc_core[dev].files_done for dev in self_devs])
                self.info_files_done_perc = sto_by_self_info_total*self.info_files_done

                if now-last_time_results_check>2:
                    last_time_results_check=now

                    crc_to_combo=defaultdict(set)

                    for dev in self_devs:
                        for (size,fullpath),val in crc_core[dev].data_dict.items():
                            if len(val)==7:
                                crc_to_combo[val[6]].add( (size,dirname(fullpath)) )

                    for size,size_dict in self_files_of_size_of_crc_items():
                        for crc,crc_dict in size_dict.items():
                            for pathnr,path,file_name,_,_,_ in crc_dict:
                                dirpath =self.paths_to_scan[pathnr]+path
                                crc_to_combo[crc].add( (size,dirpath) )

                    temp_info_groups=0
                    temp_info_dupe_space=0
                    temp_info_folders_set=set()

                    for crc,crc_combo in crc_to_combo.items():
                        if len(crc_combo)>1:
                            temp_info_groups+=1
                            for size,dirpath in crc_combo:
                                temp_info_dupe_space+=size
                                temp_info_folders_set.add(dirpath)

                    self.info_found_groups=temp_info_groups
                    self.info_found_dupe_space=temp_info_dupe_space
                    self.info_found_folders=len(temp_info_folders_set)
                    temp_info_folders_set.clear()

            elif alive_threads==0 and no_thread_started:
                break
            else:
                sleep(0.02)

        self.can_abort=False
        ########################################################################
        self.info='Merging data ...'
        self.log.info('merging data')

        for dev in self_devs:
            crc_core_dev = crc_core[dev]
            if crc_core_dev.started:
                crc_core_dev.join()

            #for (size,fullpath),val in sorted(crc_core_dev.data_dict.items(), key = lambda x : int(x[0][0]), reverse=True):
            for (size,fullpath),val in crc_core_dev.data_dict.items():
                if len(val)==7:
                    pathnr,path,file_name,mtime,ctime,inode,crc=val
                    self_files_of_size_of_crc[size][crc].add( (pathnr,path,file_name,ctime,dev,inode) )

                    self.crc_cache[dev][(inode,mtime)]=crc
        del crc_core
        ########################################################################

        self.info='Pruning data ...'
        self.log.info('pruning data')

        self_check_crc_pool_and_prune = self.check_crc_pool_and_prune
        for size in scan_results_sizes:
            self_check_crc_pool_and_prune(size)

        self.crc_cache_write()

        end=time()
        self.log.info('total time = %s',end-start)

        self.calc_crc_min_len()

        sys_exit() #thread

    def check_group_files_state(self,size,crc,operation_mode=MODE_CRC):
        self.log.info('check_group_files_state: %s %s',size,crc)

        self_get_full_path_to_scan = self.get_full_path_to_scan

        res_problems_count=0
        res_problems_dict={}

        to_remove_dict={}
        to_remove_dict_count=0

        if operation_mode in (MODE_SIMILARITY,MODE_GPS):
            group=crc
            if self.files_of_images_groups[group]:
                #overwrite size
                for pathnr,path,file_name,ctime,dev,inode,size in self.files_of_images_groups[group]:

                    full_path=self_get_full_path_to_scan(pathnr,path,file_name)

                    problem=False
                    try:
                        stat_res = stat(full_path)
                    except Exception as e:
                        self.log.error(f'check_group_files_state:{e}')
                        res_problems_dict[res_problems_count]=f'{e}|RED'
                        res_problems_count+=1
                        problem=True
                    else:
                        if stat_res.st_nlink>1:
                            res_problems_dict[res_problems_count]=f'file became hardlink:{stat_res.st_nlink},{pathnr},{path},{file_name}'
                            res_problems_count+=1
                            problem=True
                        else:
                            if (size,ctime,dev,inode) != (stat_res.st_size,stat_res.st_ctime_ns,stat_res.st_dev,stat_res.st_ino):
                                res_problems_dict[res_problems_count]=f'file changed:{pathnr},{path},{file_name},{size=},{ctime=},{dev=},{inode=},{stat_res.st_size=},{stat_res.st_ctime_ns=},{stat_res.st_dev=},{stat_res.st_ino=}'
                                res_problems_count+=1
                                problem=True
                    if problem:
                        index_tuple=(pathnr,path,file_name,ctime,dev,inode)
                        to_remove_dict[to_remove_dict_count]=index_tuple
                        to_remove_dict_count+=1
            else :
                res_problems_dict[res_problems_count]='no data'
                res_problems_count+=1

        else:
            if self.files_of_size_of_crc[size][crc]:
                for pathnr,path,file_name,ctime,dev,inode in self.files_of_size_of_crc[size][crc]:
                    full_path=self_get_full_path_to_scan(pathnr,path,file_name)

                    problem=False
                    try:
                        stat_res = stat(full_path)
                    except Exception as e:
                        self.log.error(f'check_group_files_state:{e}')
                        res_problems_dict[res_problems_count]=f'{e}|RED'
                        res_problems_count+=1
                        problem=True
                    else:
                        if stat_res.st_nlink>1:
                            res_problems_dict[res_problems_count]=f'file became hardlink:{stat_res.st_nlink},{pathnr},{path},{file_name}'
                            res_problems_count+=1
                            problem=True
                        else:
                            if (size,ctime,dev,inode) != (stat_res.st_size,stat_res.st_ctime_ns,stat_res.st_dev,stat_res.st_ino):
                                res_problems_dict[res_problems_count]=f'file changed:{pathnr},{path},{file_name},{size=},{ctime=},{dev=},{inode=},{stat_res.st_size=},{stat_res.st_ctime_ns=},{stat_res.st_dev=},{stat_res.st_ino=}'
                                res_problems_count+=1
                                problem=True
                    if problem:
                        index_tuple=(pathnr,path,file_name,ctime,dev,inode)
                        to_remove_dict[to_remove_dict_count]=index_tuple
                        to_remove_dict_count+=1
            else :
                res_problems_dict[res_problems_count]='no data'
                res_problems_count+=1

        return [val for key,val in sorted(res_problems_dict.items(),key=lambda x: x[1]) ],[val for key,val in to_remove_dict.items() ]

    def write_csv(self,file_name):
        self.log.info('writing csv file: %s',file_name)

        with open(file_name,'w') as csv_file:
            csv_file_write = csv_file.write
            csv_file_write('#size,crc,filepath\n#no checking if the path contains a comma\n')
            for size,crc_dict in self.files_of_size_of_crc_items():
                for crc,index_tuple_list in crc_dict.items():
                    csv_file_write('%s,%s,\n' % (size,crc) )
                    for index_tuple in sorted(index_tuple_list,key= lambda x : x[5]):
                        (pathnr,path,file_name,ctime,dev,inode)=index_tuple
                        full_path = self.scanned_paths[pathnr]+path

                        csv_file_write(',,%s\n' % full_path )
            self.log.info('#######################################################')

    def check_group_pool_and_prune(self,crc,crc_callback=None):
        if len(self.files_of_images_groups[crc])<2 :
            del self.files_of_images_groups[crc]
            if crc_callback:
                crc_callback(crc)

    def check_crc_pool_and_prune(self,size,crc_callback=None):
        if size in self.files_of_size_of_crc:
            for crc in list(self.files_of_size_of_crc[size]):
                if len(self.files_of_size_of_crc[size][crc])<2 :
                    del self.files_of_size_of_crc[size][crc]
                    if crc_callback:
                        crc_callback(crc)

            if len(self.files_of_size_of_crc[size])==0 :
                del self.files_of_size_of_crc[size]

    def calc_crc_min_len(self):
        self.info='CRC min length calculation ...'
        all_crcs_len=len(all_crcs:={crc for size,size_dict in self.files_of_size_of_crc_items() for crc in size_dict})

        len_temp=4
        while len({crc[0:len_temp] for crc in all_crcs})!=all_crcs_len:
            self.info='CRC min length calculation ... (%s)' % len_temp
            len_temp+=1

        self.crc_cut_len=len_temp
        self.info=''


def bind_app_globals(namespace):
    globals().update(namespace)
