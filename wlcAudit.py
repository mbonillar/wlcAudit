#!/usr/bin/python
import time
from subprocess import *
import threading
import Queue
import sys
import os
import re

flexConnectPattern = re.compile(r'(^\S+)(?:\s+)(\d+)',re.MULTILINE)
flexConnectBeginDigit = re.compile(r'^(\d+.*\b)(?:\s+)(\d+)', re.MULTILINE)

wlcGroups = {}

def runCommand(CI, command):
    try:
        proc = Popen(['getlivedata', CI, 'wlogin', command], stdout=PIPE, stderr=PIPE)
        stdout, stderr = proc.communicate()
    #output = stdout.readlines()
    except:
        print "Not able to run getlivedata"
        raise SystemExit

    return stdout.split('\n')


# example code run by this function
# getlivedata usrdcwlc01 wlogin 'show flexconnect group summary'
# getlivedata fit01ip-wlc5508-1 wlogin 'show flexconnect group summary'
# The following script run the bellow above commands, get the AP Group 
# count configured and stored them into a dictionary
results = set(runCommand('usrdcwlc01', 'show flexconnect group summary'))

for line in results:

    if "FlexConnect Group Summary" in line:
        GroupTotal = (line.split()[-1])
        print "Total Groups found: %s"%GroupTotal

    matchFlexGroupStartDigit = flexConnectBeginDigit.search(line)
    if matchFlexGroupStartDigit:
        wlcGroups[matchFlexGroupStartDigit.group(1)] = matchFlexGroupStartDigit.group(2)

    matchFlexGroup = flexConnectPattern.search(line)
    if matchFlexGroup:
        wlcGroups[matchFlexGroup.group(1)] = matchFlexGroup.group(2)

print "Group\t\tItem_Count"
for Key, Values in wlcGroups.items():
    print Key + "\t\t" + Values



