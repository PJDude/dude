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

class DudeCoreImageMixin:
    def get_gps_data(self,exif_data):
        def convert_to_degrees(value):
            d = float(value[0].num) / float(value[0].den)
            #print(value[0],value[0].num,value[0].den)
            #degrees
            m = float(value[1].num) / float(value[1].den)
            #print(value[1],value[0].num,value[1].den)
            #minutes
            s = float(value[2].num) / float(value[2].den)
            #print(value[2],value[0].num,value[2].den,'\n')
            #seconds
            return d + (m / 60.0) + (s / 3600.0)

        if all(key in exif_data for key in self.gps_keys):
            gps_data = {}
            gps_data['LatitudeRef'] = exif_data['GPS GPSLatitudeRef'].printable
            gps_data['Latitude'] = exif_data['GPS GPSLatitude'].values
            gps_data['LongitudeRef'] = exif_data['GPS GPSLongitudeRef'].printable
            gps_data['Longitude'] = exif_data['GPS GPSLongitude'].values

            lat = convert_to_degrees(gps_data['Latitude'])
            if gps_data['LatitudeRef'] != 'N':
                lat = -lat

            lon = convert_to_degrees(gps_data['Longitude'])
            if gps_data['LongitudeRef'] != 'E':
                lon = -lon

            return (lat, lon)

        return None

    def images_data_cache_read(self):
        self.info='image hashes cache read'

        self.log.info('reading image hashes cache')

        try:
            with open(sep.join([self.cache_dir,'imagescache.dat']), "rb") as dat_file:
                self.images_data_cache = decode_images_data_cache(ZstdDecompressor().decompress(dat_file.read()))
        except Exception as e1:
            self.log.warning(e1)
            self.images_data_cache = defaultdict(dict)
        else:
            self.log.info(f'image hashes cache loaded.')

        self.info=''

    def images_data_cache_write(self):
        self.info='Writing ih cache ...'

        Path(self.cache_dir).mkdir(parents=True,exist_ok=True)

        self.log.info(f'writing images hashes cache')
        try:
            with open(sep.join([self.cache_dir,'imagescache.dat']), "wb") as dat_file:
                dat_file.write(ZstdCompressor(level=9,threads=-1).compress(encode_images_data_cache(self.images_data_cache)))
                self.log.info('writing images hashes cache')
        except Exception as e:
            self.log.error(f'writing images hashes cache error: {e}.')

        #!!!
        del self.images_data_cache

        self.info=''

    def images_processing_in_thread(self,i,hash_size,all_rotations,source_dict,result_dict,image_min_size_pixels,image_max_size_pixels,gps_mode):
        #print('images_processing_in_thread',i,hash_size,all_rotations,image_min_size_pixels,image_max_size_pixels,gps_mode)

        from PIL.Image import open as image_open,new as image_new, alpha_composite as image_alpha_composite

        if gps_mode:
            from exifread import process_file as exifread_process_file
        else:
            from imagehash import average_hash,phash,dhash

        use_min_size_pixels = bool(image_min_size_pixels!=0)
        use_max_size_pixels = bool(image_max_size_pixels!=0)
        use_size_pixels = use_min_size_pixels or use_max_size_pixels

        def my_hash_combo(file,hash_size):
            return tuple([row_elem for hashkind in [average_hash(file,hash_size).hash,phash(file,hash_size).hash,dhash(file,hash_size).hash] for hashrow in hashkind for row_elem in hashrow])

        self_get_gps_data = self.get_gps_data

        for index_tuple,fullpath in sorted(source_dict.items(), key = lambda x : x[0][6], reverse=True):
            if self.abort_action:
                break

            #width,height,gps,hashes
            curr_res = result_dict[index_tuple]=[0,0,None,None]

            try:
                file = image_open(fullpath)

                if use_size_pixels:
                    curr_res[0] = width = file.width
                    curr_res[1] = height = file.height

                    if use_min_size_pixels:
                        if min(width,height)<image_min_size_pixels:
                            continue

                    if use_max_size_pixels:
                        if max(width,height)>image_max_size_pixels:
                            continue

                if gps_mode:
                    try:
                        with open(fullpath, 'rb') as image_file:
                            curr_res[2] = self_get_gps_data(exifread_process_file(image_file)) #brak danych rowniez cache'ujemy
                    except Exception as e_gps:
                        print('images_processing_in_thread error:',e_gps)

                    continue

                if file.mode != 'RGBA':
                    file = file.convert("RGBA")

                file = image_alpha_composite(image_new('RGBA', file.size, (255,255,255)), file)

            except Exception as e:
                self.log.error(f'opening file: {fullpath} error: {e}.')
                continue

            if all_rotations:
                file_rotate = file.rotate
                try:
                    curr_res[3]=( my_hash_combo(file,hash_size),my_hash_combo(file_rotate(90,expand=True),hash_size),my_hash_combo(file_rotate(180,expand=True),hash_size),my_hash_combo(file_rotate(270,expand=True),hash_size) )

                except Exception as e:
                    self.log.error(f'hashing file: {fullpath} error: {e}.')
                    print(e)
                    continue
            else:
                try:
                    curr_res[3]=(my_hash_combo(file,hash_size),None,None,None)

                except Exception as e:
                    self.log.error(f'hashing file: {fullpath} error: {e}.')
                    print(e)
                    continue

        sys_exit() #thread

    def images_processing(self,operation_mode,hash_size,all_rotations,image_min_size_pixels=0,image_max_size_pixels=0):
        #print('images_processing',operation_mode,hash_size,all_rotations,image_min_size_pixels,image_max_size_pixels)
        #musi tu byc - inaczej pyinstaller & nuitka nie dzialaja

        use_min_size_pixels = bool(image_min_size_pixels!=0)
        use_max_size_pixels = bool(image_max_size_pixels!=0)
        use_size_pixels = use_min_size_pixels or use_max_size_pixels

        gps_mode = bool(operation_mode==MODE_GPS)
        similarity_mode = bool(operation_mode==MODE_SIMILARITY)

        self.images_data_cache_read()
        self.scanned_paths=self.paths_to_scan.copy()

        self.info_size_done=0
        self.info_files_done=0

        self.abort_action=False
        self.can_abort=True

        self.info = 'Cache reading'
        self.info_line = 'Cache reading ...'

        anything_new=False

        self.scan_results_images_hashes={}

        max_threads = cpu_count()

        images_processing_threads_source = {i:{} for i in range(max_threads)}
        images_processing_threads_results = {i:{} for i in range(max_threads)}

        images_processing_threads = {i:Thread(target=lambda iloc=i: self.images_processing_in_thread(iloc,hash_size,all_rotations,
                            images_processing_threads_source[iloc],
                            images_processing_threads_results[iloc],
                            image_min_size_pixels,image_max_size_pixels,gps_mode),daemon=True) for i in range(max_threads)}

        thread_index=0

        images_quantity_cache_read=0
        images_quantity_need_to_calculate=0

        size_from_cache = 0
        size_to_calculate = 0

        self_scan_results_image_to_gps = self.scan_results_image_to_gps

        rotations_list = (0,1,2,3) if all_rotations else (0,)

        self_get_full_path_to_scan = self.get_full_path_to_scan

        self_images_data_cache = self.images_data_cache
        self_images_data_cache_dimensions=self_images_data_cache['dimensions']
        self_images_data_cache_gps=self_images_data_cache['gps']
        self_images_data_cache_hashes=self_images_data_cache['hashes']

        for pathnr,path,file_name,mtime,ctime,dev,inode,size in sorted(self.scan_results_images, key = lambda x : x[7], reverse=True):
            if use_size_pixels:
                dict_key_dimensions = (dev,inode,mtime)
                if dict_key_dimensions in self_images_data_cache_dimensions:
                    if val := self_images_data_cache_dimensions[dict_key_dimensions]:
                        width,height = val
                        if use_min_size_pixels:
                            if min(width,height)<image_min_size_pixels:
                                continue
                        if use_max_size_pixels:
                            if max(width,height)>image_max_size_pixels:
                                continue

            if gps_mode:
                dict_key_proximity = (dev,inode,mtime)
                if dict_key_proximity in self_images_data_cache_gps:
                    if val := self_images_data_cache_gps[dict_key_proximity]:
                        self_scan_results_image_to_gps[(dev,inode)] = val

                    images_quantity_cache_read+=1
                    size_from_cache += size

                    continue

                images_quantity_need_to_calculate += 1
                size_to_calculate += size

                images_processing_threads_source[thread_index][(pathnr,path,file_name,mtime,ctime,dev,inode,size)]=self_get_full_path_to_scan(pathnr,path,file_name)
                thread_index = (thread_index+1) % max_threads

            elif similarity_mode:
                all_rotations_from_cache = True
                self_scan_results_images_hashes = self.scan_results_images_hashes

                for rotation in rotations_list:
                    dict_key = (dev,inode,mtime,hash_size,rotation)

                    if dict_key in self_images_data_cache_hashes:
                        #pass
                        if val := self_images_data_cache_hashes[dict_key]:
                            self_scan_results_images_hashes[(pathnr,path,file_name,ctime,dev,inode,size,rotation)] = val
                    else:
                        all_rotations_from_cache = False
                        break

                if all_rotations_from_cache:
                    images_quantity_cache_read+=1
                    size_from_cache += size
                else:
                    images_processing_threads_source[thread_index][(pathnr,path,file_name,mtime,ctime,dev,inode,size)]=self_get_full_path_to_scan(pathnr,path,file_name)
                    thread_index = (thread_index+1) % max_threads

                    images_quantity_need_to_calculate += 1
                    size_to_calculate += size

        self.info_total = images_quantity_cache_read + images_quantity_need_to_calculate
        self.sum_size = size_from_cache + size_to_calculate

        self.info = self.info_line = 'Gathering images gps data ...' if gps_mode else 'Images hashing ...'

        for i in range(max_threads):
            images_processing_threads[i].start()

        self.info_size_done=0
        self.info_files_done=0

        self.info_size_done_perc = 0
        self.info_files_done_perc = 0

        sto_by_self_info_total = 100.0/self.info_total if self.info_total else 0.0
        sto_by_self_sum_size = 100.0/self.sum_size if self.sum_size else 0.0

        while any((images_processing_threads[i].is_alive() for i in range(max_threads) )):
            self.info_size_done = size_from_cache + sum([size for pathnr,path,file_name,mtime,ctime,dev,inode,size in images_processing_threads_results[i] for i in range(max_threads)])
            self.info_files_done = images_quantity_cache_read + sum([len(images_processing_threads_results[i]) for i in range(max_threads)])

            self.info_size_done_perc = sto_by_self_sum_size*self.info_size_done
            self.info_files_done_perc = sto_by_self_info_total*self.info_files_done
            sleep(0.05)

        self.info = self.info_line = 'Joining threads ...'

        for i in range(max_threads):
            images_processing_threads[i].join()

        del images_processing_threads

        self.info = self.info_line = 'Data merging ...'

        self_images_data_cache = self.images_data_cache

        for i in range(max_threads):
            for (pathnr,path,file_name,mtime,ctime,dev,inode,size),(width,height,gps,ihash_rotations) in images_processing_threads_results[i].items():
                if ihash_rotations:
                    for rotation,ihash in enumerate(ihash_rotations):
                        if (rotation in rotations_list) and ihash:
                            self_scan_results_images_hashes[(pathnr,path,file_name,ctime,dev,inode,size,rotation)]=ihash
                            self_images_data_cache_hashes[(dev,inode,mtime,hash_size,rotation)]=ihash
                            anything_new=True
                if gps_mode: # and gps brak danych gps tez mozna cacheowac
                    self_images_data_cache_gps[(dev,inode,mtime)]=gps
                    if gps:
                        #..ale nie ustawiać
                        self_scan_results_image_to_gps[(dev,inode)] = gps
                    anything_new=True

                if width and height:
                    self_images_data_cache_dimensions[(dev,inode,mtime)]=(width,height)
                    anything_new=True

        if anything_new:
            self.info = self.info_line = 'Writing cache ...'
            self.images_data_cache_write()

        sys_exit() #thread

    def similarity_clustering(self,hash_size,distance,all_rotations):
        #from sklearn.cluster import DBSCAN

        self.info_line = self.info = 'Preparing data pool ...'

        self_scan_results_images_hashes = self.scan_results_images_hashes

        keys = list(sorted(self_scan_results_images_hashes, key=lambda x :x[6],reverse = True))
        pool = [self_scan_results_images_hashes[key] for key in keys]
        del self_scan_results_images_hashes

        self_files_of_images_groups = self.files_of_images_groups = {}

        if pool:
            de_norm_distance = distance*hash_size*0.33*0.25+0.001

            self.info_line = self.info = 'Clustering ...'

            t0=perf_counter()
            self.log.info(f'start DBSCAN')

            labels = DBSCAN(eps=de_norm_distance, min_samples=2,n_jobs=-1,metric='manhattan',algorithm='kd_tree').fit(pool).labels_
            del pool

            t1=perf_counter()
            self.log.info(f'DBSCAN end. Time:{t1-t0}')

            #with rotation variants
            groups_dict = defaultdict(set)

            self.info_line = self.info = 'Separating groups ...'

            for label,key in zip(labels,keys):
                if label!=-1:
                    groups_dict[label].add(key)

            del labels
            del keys

            ##############################################
            #kazdy plik tylko raz
            self.info_line = self.info = 'Pruning "multiple rotations" data ...'

            files_already_in_group=set()
            files_already_in_group_add = files_already_in_group.add

            pruned_groups_dict = defaultdict(set)
            for label in [ label for label,number in sorted(groups_dict.items(),key=lambda x : len(x[1]), reverse=True) ]:
                #print(f'{label=}',type(label))
                for key in groups_dict[label]:
                    #print(f'    {key=}')

                    (pathnr,path,file_name,ctime,dev,inode,size,rotation) = key
                    file_key = (dev,inode)
                    key_without_rotation = (pathnr,path,file_name,ctime,dev,inode,size)

                    if file_key not in files_already_in_group:
                        files_already_in_group_add(file_key)
                        pruned_groups_dict[label].add(key_without_rotation)
                    #else:
                        #print('pruning file',path,file_name,rotation)

            del groups_dict

            ##############################################

            groups_digits=len(str(len(pruned_groups_dict)))

            relabel_nr=0
            for label,keys in sorted(pruned_groups_dict.items(), key = lambda x : max([y[6] for y in x[1]]),reverse=True ):
                if len(keys)>1:
                    self_files_of_images_groups[f'G{str(relabel_nr).zfill(groups_digits)}'] = keys
                    relabel_nr+=1

        sys_exit() #thread

    def gps_clustering(self,distance):
        #from sklearn.cluster import DBSCAN
        from math import radians

        self.scanned_paths=self.paths_to_scan.copy()

        self.info_line = self.info = 'Preparing data pool ...'
        #pathnr,path,file_name,ctime,dev,inode,size,

        self_scan_results_image_to_gps = self.scan_results_image_to_gps

        keys=[(path_nr,subpath,name,ctime,dev,ino,size) for (path_nr,subpath,name,mtime,ctime,dev,ino,size) in sorted(self.scan_results_images, key=lambda x :[7],reverse = True) if (dev,ino) in self_scan_results_image_to_gps]
        pool = [(radians(lo), radians(la)) for (_, _, _, _, dev, ino, _) in keys for lo, la in [self_scan_results_image_to_gps[(dev, ino)]]]

        #used in tooltips
        #del self.scan_results_image_to_gps

        self_files_of_images_groups = self.files_of_images_groups = {}

        #epsilon_km = 0.5  # Maksymalna odległość między punktami w kilometrach
        #epsilon = epsilon_km / 6371.0  # Zamiana na radiany (6371 km = promień Ziemi)
        epsilon = (0.001 + distance) / 6371.0  # Zamiana na radiany (6371 km = promień Ziemi)

        if pool:
            self.info_line = self.info = 'Clustering ...'

            t0=perf_counter()
            self.log.info(f'start DBSCAN')
            labels = DBSCAN(eps=epsilon, min_samples=2,n_jobs=-1,metric='haversine',algorithm='ball_tree').fit(pool).labels_
            t1=perf_counter()
            self.log.info(f'DBSCAN end. Time:{t1-t0}')

            groups_dict = defaultdict(set)

            self.info_line = self.info = 'Separating groups ...'

            for label,key in zip(labels,keys):
                if label!=-1:
                    groups_dict[label].add(key)

            ##############################################

            groups_digits=len(str(len(groups_dict)))

            relabel_nr=0
            for label,keys in sorted(groups_dict.items(), key = lambda x : max([y[6] for y in x[1]]),reverse=True ):
                if len(keys)>1:
                    self_files_of_images_groups[f'G{str(relabel_nr).zfill(groups_digits)}'] = keys
                    relabel_nr+=1

        sys_exit() #thread


def bind_app_globals(namespace):
    globals().update(namespace)
