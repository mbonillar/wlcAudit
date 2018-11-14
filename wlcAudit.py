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
    """ Audit a WLC, extract AP name, mac address and CDP information like
        Switch the APs are connected to and Switch Interface.
    """

    def __init__(self, ciName):
        self.ciName = ciName


    def runCommand(self, command):
        try:
            proc = Popen(['getlivedata', self.ciName, 'wlogin', command], stdout=PIPE, stderr=PIPE)
            stdout, stderr = proc.communicate()
        #output = stdout.readlines()
        except:
            print "Passing on %s"%ciName

        return stdout.split('\n')


    def extractGroups(self, flexConnectGroups):
        # some flexconnect groups begin with digits 
        # there's two ways to detect group names
        flexConnectPattern = re.compile(r'(^\S+)(?:\s+)(\d+)',re.MULTILINE)
        flexConnectBeginDigit = re.compile(r'^(\d+.*\b)(?:\s+)(\d+)', re.MULTILINE)

        wlcGroups['FlexGroupName'] = {}
        for line in flexConnectGroups:

            #check if line if empty, if so it will continue with next iteration
            if not line:
                continue

            if "FlexConnect Group Summary" in line:
                GroupTotal = (line.split()[-1])
                print "Total Groups found: %s"%GroupTotal

            matchFlexGroupStartDigit = flexConnectBeginDigit.search(line)
            if matchFlexGroupStartDigit:
                FlexGroupName = matchFlexGroupStartDigit.group(1)
                FlexGroupCount = int(matchFlexGroupStartDigit.group(2))

            matchFlexGroup = flexConnectPattern.search(line)
            if matchFlexGroup:
                FlexGroupName = matchFlexGroup.group(1)
                FlexGroupCount = int(matchFlexGroup.group(2))

            wlcGroups['FlexGroupName'] = {FlexGroupName:{}}
            wlcGroups['FlexGroupName'][FlexGroupName].update({'count': FlexGroupCount})


    def getAPs(self, apGroup, FlexGroupName):
        # APs that are joined to flexConnect are identified by the following RegEx pattern
        otherAPsPattern = re.compile(r'^([0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+)(?:\s+)(?:Manual\s+No)',re.MULTILINE)
        # APs that are not joined to flexConnect are identified with the following pattern
        joinedAPsPattern = re.compile(r'^([0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+:[0-9a-z]+)(?:\s+)(?!Manual|Cloud)([a-zA-Z0-9\-_]+)(?:\s+)(\w+)',re.MULTILINE)
        
        # Following loop will extract information: AP Name, MAc Address and Status(Online, Not Joined)
        # and save it to the dictionary
        wlcGroups['FlexGroupName'][FlexGroupName].update({'apName':{}})
        for line in apGroup:

            matchNotJoined = otherAPsPattern.search(line)
            if matchNotJoined:
                macAddress = matchNotJoined.group(1)
                apName = 'NotAssigned_' + macAddress
                apStatus = 'Not Joined'

            matchJoined = joinedAPsPattern.search(line) 
            if matchJoined:
                macAddress = matchJoined.group(1)
                apName = matchJoined.group(2)
                apStatus = matchJoined.group(3)
            
            # this statement will make sure that if line in apGroup does not match 
            # the regular expressions the variables macAddress, apName and apStatus
            # won't be added with "Null" values to the dictionary
            try:
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'].update({apName:{}})
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'macAddress':macAddress})
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'status':apStatus})
            except:
                pass


    def get_cdpInfo(self, apName):
        # Run the following command and extract CDP neighbor information
        command = 'show ap cdp neighbors ap-name' + apName
        results = self.runCommand(command)
        for line in results:
            print line
        raise SystemExit


def main():

    # example code run by this function
    # getlivedata usrdcwlc01 wlogin 'show flexconnect group summary'
    # getlivedata fit01ip-wlc5508-1 wlogin 'show flexconnect group summary'
    # The following script run the bellow above commands, get the AP Group 
    # count configured and stored them into a dictionary
    ciName = 'usrdcwlc01'

    wlc = WlcAudit(ciName)
    command = 'show flexconnect group summary'
    results = set(wlc.runCommand(command))
    wlc.extractGroups(results)

    for FlexGroupName in wlcGroups['FlexGroupName'].keys():

        # if there's no APs Joined in FlexGroup Name skip the group
        if wlcGroups['FlexGroupName'][FlexGroupName]['count'] == 0:
            continue
        else:
            command = 'show flexconnect group detail ' + FlexGroupName + ' aps'
            results = set(wlc.runCommand(command))

            # run the method to extract AP information: name, mac address
            wlc.getAPs(results, FlexGroupName)
            print wlcGroups

            #wlc.get_cdpInfo(apName)
            #print wlcGroups

            if wlcGroups['FlexGroupName'][FlexGroupName]['count'] == 11:
                
                raise SystemExit
                print "Passing " + FlexGroupName + " to CDP neighbor Discovery"
                for apName in wlcGroups['FlexGroupName'][FlexGroupName].keys():
                    wlc.get_cdpInfo(apName)



if __name__ == '__main__':
    main()

