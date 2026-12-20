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

import logging
from time import perf_counter
from traceback import format_stack

l_info = logging.info
l_error = logging.error

def block_and_log(func):
    def block_and_log_wrapp(self,*args,**kwargs):
        self.processing_off(f'b&l_wrapp:{func.__name__}')
        l_info("b&l '%s' start",func.__name__)

        try:
            res=func(self,*args,**kwargs)
        except Exception as e:
            self.status('block_and_log_wrapp func:%s error:%s args:%s kwargs:%s' % (func.__name__,e,args,kwargs) )
            l_error('block_and_log_wrapp func:%s error:%s args:%s kwargs: %s',func.__name__,e,args,kwargs)
            l_error(''.join(format_stack()))
            self.get_info_dialog_on_main().show('INTERNAL ERROR block_and_log_wrapp',f'{func.__name__}\n' + str(e))
            res=None

        self.processing_on()

        l_info("b&l '%s' end",func.__name__)
        return res
    return block_and_log_wrapp

def block(func):
    def block_wrapp(self,*args,**kwargs):
        self.processing_off(f'block_wrapp:{func.__name__}')

        try:
            res=func(self,*args,**kwargs)
        except Exception as e:
            self.status('block_wrapp func:%s error:%s args:%s kwargs:%s' % (func.__name__,e,args,kwargs) )
            l_error('block_wrapp func:%s error:%s args:%s kwargs: %s',func.__name__,e,args,kwargs)
            l_error(''.join(format_stack()))
            self.get_info_dialog_on_main().show('INTERNAL ERROR block_wrapp',f'{func.__name__}\n' + str(e))
            res=None

        self.processing_on()

        return res
    return block_wrapp

def catched(func):
    def catched_wrapp(self,*args,**kwargs):
        try:
            return func(self,*args,**kwargs)
        except Exception as e:
            self.status('catched_wrapp func:%s error:%s args:%s kwargs:%s' % (func.__name__,e,args,kwargs) )
            l_error('catched_wrapp func:%s error:%s args:%s kwargs: %s',func.__name__,e,args,kwargs)
            l_error(''.join(format_stack()))
            self.get_info_dialog_on_main().show('INTERNAL ERROR catched_wrapp','%s %s' % (func.__name__,str(e)) )
            return None
    return catched_wrapp

def logwrapper(func):
    def logwrapper_wrapp(self,*args,**kwargs):
        l_info("logwrapper '%s' start",func.__name__)
        start = perf_counter()
        try:
            res=func(self,*args,**kwargs)
        except Exception as e:
            self.status('logwrapper_wrapp func:%s error:%s args:%s kwargs:%s' % (func.__name__,e,args,kwargs) )
            l_error('logwrapper_wrapp func:%s error:%s args:%s kwargs: %s',func.__name__,e,args,kwargs)
            l_error(''.join(format_stack()))
            self.get_info_dialog_on_main().show('INTERNAL ERROR logwrapper_wrapp','%s %s' % (func.__name__,str(e)) )
            res=None

        l_info("logwrapper '%s' end. BENCHMARK TIME:%s",func.__name__,perf_counter()-start)
        return res
    return logwrapper_wrapp

def restore_status_line(func):
    def restore_status_line_wrapp(self,*args,**kwargs):

        prev=self.status_curr_text
        try:
            res=func(self,*args,**kwargs)
        except Exception as e:
            self.status('restore_status_line_wrapp:%s:%s args:%s kwargs:%s' % (func.__name__,e,args,kwargs) )
            l_error('restore_status_line_wrapp:%s:%s args:%s kwargs:%s',func.__name__,e,args,kwargs)
            l_error(''.join(format_stack()))
            self.get_info_dialog_on_main().show('INTERNAL ERROR restore_status_line_wrapp',str(e))
            res=None
        else:
            self.status(prev)

        return res
    return restore_status_line_wrapp
