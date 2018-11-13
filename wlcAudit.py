#!/usr/bin/python
import time
from subprocess import *
import threading
import Queue
import sys
import os
import re

# declaring dictionary that will contain script information
# Flexconnect Groups, AP CDP Information
wlcGroups = {}

__slots__ = wlcGroups

class WlcAudit(object):

    def runCommand(self, CI, command):
        try:
            proc = Popen(['getlivedata', CI, 'wlogin', command], stdout=PIPE, stderr=PIPE)
            stdout, stderr = proc.communicate()
        #output = stdout.readlines()
        except:
            print "Not able to run getlivedata"
            raise SystemExit

        return stdout.split('\n')


    def extractGroups(self, flexConnectGroups):
        # some flexconnect groups begin with digits 
        # there's two ways to detect group names
        flexConnectPattern = re.compile(r'(^\S+)(?:\s+)(\d+)',re.MULTILINE)
        flexConnectBeginDigit = re.compile(r'^(\d+.*\b)(?:\s+)(\d+)', re.MULTILINE)
        for line in flexConnectGroups:

            if "FlexConnect Group Summary" in line:
                GroupTotal = (line.split()[-1])
                print "Total Groups found: %s"%GroupTotal

            matchFlexGroupStartDigit = flexConnectBeginDigit.search(line)
            if matchFlexGroupStartDigit:
                wlcGroups[matchFlexGroupStartDigit.group(1)] = {'count': int(matchFlexGroupStartDigit.group(2))}

            matchFlexGroup = flexConnectPattern.search(line)
            if matchFlexGroup:
                wlcGroups[matchFlexGroup.group(1)] = {'count':int(matchFlexGroup.group(2))}
        #for item in wlcGroups:
            #print item + "\t" + wlcGroups[item]

    def getAPs(self, apGroup, flexGroupName):
        # APs that are joined to flexConnect are identified by the following RegEx pattern
        otherAPsPattern = re.compile(r'^([0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+)(?:\s+)(?:Manual\s+No)',re.MULTILINE)
        # APs that are not joined to flexConnect are identified with the following pattern
        joinedAPsPattern = re.compile(r'^([0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+)(?:\s+)(?!Manual|Cloud)([a-zA-Z0-9\-_]+)(?:\s+)(\w+)',re.MULTILINE)
        for line in apGroup:
            matchNotJoined = otherAPsPattern.search(line)
            if matchNotJoined:
                macAddress = matchNotJoined.group(1)
                wlcGroups[flexGroupName]['macAddress'] = {}
                wlcGroups[flexGroupName]['macAddress'][macAddress] = {}
                wlcGroups[flexGroupName]['macAddress'][macAddress]['status'] = 'Not Joined'
                #print wlcGroups[flexGroupName]['macAddress']

            matchJoined = joinedAPsPattern.search(line) 
            if matchJoined:
                macAddress = matchJoined.group(1)
                apStatus = matchJoined.group(3)
                apName = matchJoined.group(2)
                wlcGroups[flexGroupName]['macAddress'] = {}
                wlcGroups[flexGroupName]['macAddress'][macAddress] = {}
                wlcGroups[flexGroupName]['macAddress'][macAddress]['status'] = apStatus
                wlcGroups[flexGroupName]['macAddress'][macAddress]['apName'] = apName
                #print wlcGroups[flexGroupName]['macAddress']


def main():

    # example code run by this function
    # getlivedata usrdcwlc01 wlogin 'show flexconnect group summary'
    # getlivedata fit01ip-wlc5508-1 wlogin 'show flexconnect group summary'
    # The following script run the bellow above commands, get the AP Group 
    # count configured and stored them into a dictionary
    ciName = 'usrdcwlc01'

    wlc = WlcAudit()
    command = 'show flexconnect group summary'
    results = set(wlc.runCommand(ciName, command))
    wlc.extractGroups(results)

    for flexGroupName in wlcGroups.keys():
        if wlcGroups[flexGroupName]['count'] != 0:
            print wlcGroups[flexGroupName]['count']
            command = 'show flexconnect group detail ' + flexGroupName + ' aps'
            output = set(wlc.runCommand(ciName, command))
            wlc.getAPs(output, flexGroupName)
            #if wlcGroups[flexGroupName]['count'] == 11:
            #    print wlcGroups
            #    raise SystemExit

if __name__ == '__main__':
    main()

