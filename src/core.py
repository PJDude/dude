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
import core_scan
import core_images
import core_hash
import core_file_ops

class DudeCore(core_scan.DudeCoreScanMixin, core_images.DudeCoreImageMixin, core_hash.DudeCoreHashMixin, core_file_ops.DudeCoreFileOpsMixin):
    reg_exp=False
    abort_action=False
    can_abort=True

    info_path_nr=0
    info_path_to_scan=''
    info_counter=0
    info_counter_images=0
    info_size_sum_images=0
    info_size_sum=0

    log_skipped=False
    operation_mode=MODE_HASH
    sum_size=0
    gps_keys=('GPS GPSLatitudeRef', 'GPS GPSLatitude', 'GPS GPSLongitudeRef', 'GPS GPSLongitude')
    scan_update_info_path_nr=None

    info_size_done=0
    info_files_done=0
    info_total=1
    info_speed=0
    info_threads='?'
    info=''

    def reset(self):
        self.scan_results_by_size=defaultdict(set)
        self.files_of_size_of_hash=defaultdict(lambda : defaultdict(set))
        self.files_of_size_of_hash_items=self.files_of_size_of_hash.items
        self.devs=()
        self.file_hash_cut_len=40
        self.scanned_paths=[]
        self.exclude_list=[]
        self.files_of_images_groups=defaultdict(set)

    def __init__(self,cache_dir,log_par):
        # Mixins resolve shared helpers and settings from this module's globals.
        core_scan.bind_app_globals(globals())
        core_images.bind_app_globals(globals())
        core_hash.bind_app_globals(globals())
        core_file_ops.bind_app_globals(globals())
        self.cache_dir=cache_dir
        self.log=log_par
        self.windows = bool(os_name=='nt')

        self.name_func = (lambda x : x.lower()) if self.windows else (lambda x : x)

        self.reset()








############################################################################################
if __name__ == "__main__":
    import logging

    import test

    LOG_DIR = "./test/log"
    Path(LOG_DIR).mkdir(parents=True,exist_ok=True)

    log=LOG_DIR + sep + strftime('%Y_%m_%d_%H_%M_%S',localtime_catched(time()) ) +'.log'

    print('log:',log)
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s', filename=log,filemode='w')

    print('dude core test ...')
    core=DudeCore('./test/cache',logging)

    TEST_DIR='test/files'
    if not path_exists(TEST_DIR):
        test.generate(TEST_DIR)

    core.set_paths_to_scan([TEST_DIR])
    core.set_exclude_masks(False,[])

    scan_thread=Thread(target=core.scan,daemon=True)
    scan_thread.start()

    while scan_thread.is_alive():
        print('Scanning ...', core.info_counter,end='\r')
        sleep(0.04)

    scan_thread.join()

    if core.sum_size:
        scan_thread=Thread(target=core.file_hash_calc,daemon=True)
        scan_thread.start()

        while scan_thread.is_alive():
            print(f'file_hash_calc...{fnumber(core.info_files_done)}/{fnumber(core.info_total)}                 ',end='\r')
            sleep(0.04)

        scan_thread.join()

    print('')
    print('Done')
