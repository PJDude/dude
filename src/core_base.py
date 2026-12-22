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

from collections import defaultdict
from threading import Thread

from pathlib import Path
from fnmatch import fnmatch
from re import search

from time import sleep,strftime,localtime,time,perf_counter

from os import stat,scandir,sep,symlink,link,cpu_count,name as os_name,rename as os_rename,remove as os_remove
from stat import FILE_ATTRIBUTE_HIDDEN as stat_FILE_ATTRIBUTE_HIDDEN

from os.path import dirname,relpath,normpath,basename,join as path_join,abspath as abspath,exists as path_exists,isdir as path_isdir

if os_name=='nt':
    from subprocess import CREATE_NO_WINDOW

from sys import exit as sys_exit
from msgpack import packb as msgpack_packb,unpackb as msgpack_unpackb
from zstandard import ZstdCompressor,ZstdDecompressor

from pi_heif import register_heif_opener
register_heif_opener()

#lazyfied
#from hashlib import sha1
#from subprocess import run as subprocess_run
#from send2trash import send2trash

#from PIL.Image import open as image_open,new as image_new, alpha_composite as image_alpha_composite
#from imagehash import average_hash,phash,dhash

from sklearn.cluster import DBSCAN

DELETE=0
SOFTLINK=1
HARDLINK=2
WIN_LNK=3

IMAGES_EXTENSIONS = ('.jpeg','.jpg','.jp2','.jpx','.j2k','.png','.bmp','.dds','.dib','.gif','.tga','.tiff','.tif','.webp','.xbm','.ico','.heic','.heif')

def localtime_catched(t):
    try:
        #mtime sometimes happens to be negative (Virtual box ?)
        return localtime(t)
    except:
        return localtime(0)

def bytes_to_str(num):
    if num < 1024:
        return "%sB" % num

    numx100=num*100

    for unit in ('kB','MB','GB','TB'):
        numx100 //= 1024
        if numx100 < 102400:
            s=str(numx100)
            s_main,s_frac=s[:-2],s[-2:]

            if s_frac_strip := s_frac.rstrip('0'):
                return "%s.%s%s" % (s_main,s_frac_strip,unit)

            return "%s%s" % (s_main,unit)

    return "BIG"

def str_to_bytes(string):
    try:
        string = string.replace(' ','').lower().rstrip('b')
        string_endswith = string.endswith
        for suffix,weight in ( ('k',1024),('m',1024*1024),('g',1024*1024*1024),('t',1024*1024*1024*1024) ):
            if string_endswith(suffix):
                return int(string[0:-1]) * weight #no decimal point

        return int(string)
    except:
        return -1

def fnumber(num):
    return str(format(num,',d').replace(',',' '))

CACHE_FORMAT_MAGIC='dude-cache'
CACHE_FORMAT_VERSION=1

def _cache_unpack_payload(data,cache_type):
    payload=msgpack_unpackb(data,raw=False,strict_map_key=True)
    if not isinstance(payload,dict) or \
            payload.get('format')!=CACHE_FORMAT_MAGIC or \
            payload.get('version')!=CACHE_FORMAT_VERSION or \
            payload.get('type')!=cache_type:
        raise ValueError(f'unsupported {cache_type} cache format')
    return payload

def _cache_int(value):
    if isinstance(value,bool) or not isinstance(value,int):
        raise ValueError('invalid integer in cache')
    return value

def encode_file_hash_cache(cache):
    entries=[
        [inode,mtime,file_hash]
        for (inode,mtime),file_hash in cache.items()
    ]
    return msgpack_packb({
        'format':CACHE_FORMAT_MAGIC,
        'version':CACHE_FORMAT_VERSION,
        'type':'file_hash',
        'entries':entries,
    },use_bin_type=True)

def decode_file_hash_cache(data):
    payload=_cache_unpack_payload(data,'file_hash')
    entries=payload.get('entries')
    if not isinstance(entries,list):
        raise ValueError('invalid file hash cache entries')

    cache={}
    for entry in entries:
        if not isinstance(entry,list) or len(entry)!=3:
            raise ValueError('invalid file hash cache entry')
        inode,mtime,file_hash=entry
        if not isinstance(file_hash,str):
            raise ValueError('invalid file hash cache hash')
        cache[(_cache_int(inode),_cache_int(mtime))]=file_hash
    return cache

def encode_images_data_cache(cache):
    hashes=[
        [dev,inode,mtime,hash_size,rotation,[bool(bit) for bit in ihash]]
        for (dev,inode,mtime,hash_size,rotation),ihash in cache['hashes'].items()
    ]
    gps=[
        [dev,inode,mtime,None if coordinates is None else list(coordinates)]
        for (dev,inode,mtime),coordinates in cache['gps'].items()
    ]
    dimensions=[
        [dev,inode,mtime,width,height]
        for (dev,inode,mtime),(width,height) in cache['dimensions'].items()
    ]
    return msgpack_packb({
        'format':CACHE_FORMAT_MAGIC,
        'version':CACHE_FORMAT_VERSION,
        'type':'images',
        'hashes':hashes,
        'gps':gps,
        'dimensions':dimensions,
    },use_bin_type=True)

def decode_images_data_cache(data):
    payload=_cache_unpack_payload(data,'images')
    cache=defaultdict(dict)

    hashes=payload.get('hashes')
    if not isinstance(hashes,list):
        raise ValueError('invalid image hash cache entries')
    for entry in hashes:
        if not isinstance(entry,list) or len(entry)!=6 or not isinstance(entry[5],list):
            raise ValueError('invalid image hash cache entry')
        dev,inode,mtime,hash_size,rotation,bits=entry
        if not all(type(bit) is bool for bit in bits):
            raise ValueError('invalid image hash bits')
        cache['hashes'][(
            _cache_int(dev),_cache_int(inode),_cache_int(mtime),
            _cache_int(hash_size),_cache_int(rotation),
        )]=tuple(bits)

    gps=payload.get('gps')
    if not isinstance(gps,list):
        raise ValueError('invalid GPS cache entries')
    for entry in gps:
        if not isinstance(entry,list) or len(entry)!=4:
            raise ValueError('invalid GPS cache entry')
        dev,inode,mtime,coordinates=entry
        if coordinates is not None:
            if not isinstance(coordinates,list) or len(coordinates)!=2 or \
                    not all(isinstance(value,(int,float)) and not isinstance(value,bool) for value in coordinates):
                raise ValueError('invalid GPS coordinates')
            coordinates=tuple(coordinates)
        cache['gps'][(_cache_int(dev),_cache_int(inode),_cache_int(mtime))]=coordinates

    dimensions=payload.get('dimensions')
    if not isinstance(dimensions,list):
        raise ValueError('invalid image dimensions cache entries')
    for entry in dimensions:
        if not isinstance(entry,list) or len(entry)!=5:
            raise ValueError('invalid image dimensions cache entry')
        dev,inode,mtime,width,height=entry
        cache['dimensions'][(_cache_int(dev),_cache_int(inode),_cache_int(mtime))]=(
            _cache_int(width),_cache_int(height),
        )

    return cache

class FileHashThreadedCalc:
    def __init__(self,log):
        self.log=log

        self.data_dict={}

        self.file_info=(0,None)
        self.progress_info=0
        self.abort_action=False
        self.started=False
        self.thread = Thread(target=self.calc,daemon=True)
        self.log.info('FileHashThreadedCalc %s initialized',self)
        self.size_done = 0
        self.files_done = 0
        self.thread_is_alive = self.thread.is_alive

    def __del__(self):
        self.log.info("FileHashThreadedCalc %s gets destroyed",self)

    def abort(self):
        self.abort_action=True

    def calc(self):
        from hashlib import sha1

        size_threshold=8*1024*1024
        block_size=1*1024*1024

        self.started=True

        self_data_dict = self.data_dict

        self.size_done = 0
        self.files_done = 0

        files_done_local = 0

        for (size,fullpath),(pathnr,path,file_name,mtime,ctime,inode) in list(sorted(self_data_dict.items(),key = lambda x : int(x[0][0]),reverse=True)):
            try:
                file_handle=open(fullpath,'rb')
            except Exception as e:
                self.log.error(e)

                if self.abort_action:
                    sys_exit()
            else:
                if size<size_threshold:
                    self_data_dict[(size,fullpath)]=(pathnr,path,file_name,mtime,ctime,inode,sha1(file_handle.read()).hexdigest())
                    file_handle.close()

                    if self.abort_action:
                        sys_exit()
                else:
                    hasher = sha1()
                    hasher_update=hasher.update

                    file_handle_read_block_size=lambda : file_handle.read(block_size)
                    while chunk := file_handle_read_block_size():
                        hasher_update(chunk)

                        self.progress_info+=len(chunk)

                        if self.abort_action:
                            break

                    self.progress_info=0
                    file_handle.close()

                    if self.abort_action:
                        sys_exit()  #thread

                    #only complete result
                    self_data_dict[(size,fullpath)]=(pathnr,path,file_name,mtime,ctime,inode,hasher.hexdigest())

            self.size_done += size
            files_done_local += 1
            self.files_done = files_done_local

        sys_exit()  #thread

    def start(self):
        self.log.info('FileHashThreadedCalc %s start',self)
        return self.thread.start()

    def join(self):
        self.log.info('FileHashThreadedCalc %s join',self)
        self.thread.join()

windows = bool(os_name=='nt')

def is_hidden_win(filepath):
    return bool(stat(filepath).st_file_attributes & stat_FILE_ATTRIBUTE_HIDDEN)

def is_hidden_lin(filepath):
    return basename(abspath(filepath)).startswith('.')

is_hidden = is_hidden_win if windows else is_hidden_lin

MODE_HASH = 0
MODE_SIMILARITY = 1
MODE_GPS = 2

