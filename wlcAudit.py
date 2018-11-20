#!/usr/bin/python
import time
import subprocess
import threading
import Queue
import sys
import os
import re
import json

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
            proc = subprocess.Popen(['getlivedata', self.ciName, 'wlogin', command], stdout=PIPE, stderr=PIPE)
            stdout, stderr = proc.communicate()
        #output = stdout.readlines()
        except:
            print "Passing on %s"%ciName

        return set(stdout.split('\n'))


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

            wlcGroups['FlexGroupName'].update({FlexGroupName:{}})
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


    def get_cdpInfo(self, apName, FlexGroupName, results):
        # Run the following command and extract CDP neighbor information
        # the following pattern will match
        # MBUS-Industry-23C6  10.50.128.51  MBUS-Industry-SW2.REYESHOLDINGS.COM  GigabitEthernet0/7
        # Group 1.  0-18    `MBUS-Industry-23C6`
        # Group 2.  20-32   `10.50.128.51`
        # Group 3.  62-97   `MBUS-Industry-SW2.REYESHOLDINGS.COM`
        # Group 4.  99-117  `GigabitEthernet0/7`
        cdpNeighborPattern = re.compile(r'(\b.+\b)(?:\s+)(\d+\.\d+\.\d+\.\d+)(?:\s+)(\b\S+\b)(?:\s+)(.+)')
        for line in results:
            # seach each line of the results for the matching pattern
            cdpInfoMatch = cdpNeighborPattern.search(line)
            if cdpInfoMatch:
                apIpAddress = cdpInfoMatch.group(2)
                neighborName = cdpInfoMatch.group(3)
                neighborIntName = cdpInfoMatch.group(4)
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'ipAddress': apIpAddress})
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'neighborName': neighborName})
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'neighborIntName': neighborIntName})
        

    def apInventoryInfo(self, apName, FlexGroupName, results):
        # This module will collect Access Point SerialNumber and Model Number
        # (Cisco Controller) >show ap inventory RCCB_LA_bb64
        # NAME: "AP2700"    , DESCR: "Cisco Aironet 2700 Series (IEEE 802.11n) Access Point"
        # PID: AIR-CAP2702E-B-K9,  VID: V03,  SN: FJC2135N0PD
        apInventoryPattern = re.compile(r'(?:PID:\s+)(\b[a-zA-Z0-9\-]+\b)(?:,.+)(?:SN:\s+)(.+$)')
        for line in results:
            
            # PID: AIR-AP2802E-B-K9,  VID: V,  SN: FJC2235M328
            # Group 1.  `AIR-AP2802E-B-K9`
            # Group 2.  `FJC2235M328`
            inventoryMatch = apInventoryPattern.search(line)
            if inventoryMatch:
                apModel = inventoryMatch.group(1)
                apSerial = inventoryMatch.group(2)
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'apModel': apModel})
                wlcGroups['FlexGroupName'][FlexGroupName]['apName'][apName].update({'apSerial': apSerial})

    @staticmethod
    def export_to_json():
        with open(WlcAudit.ciName + '_Audit.json', 'w') as outputFile:
            json.dump(wlcGroups, outputFile)


def main():

    startTime = time.time()

    # example code run by this function
    # getlivedata usrdcwlc01 wlogin 'show flexconnect group summary'
    # getlivedata fit01ip-wlc5508-1 wlogin 'show flexconnect group summary'
    # The following script run the bellow above commands, get the AP Group 
    # count configured and stored them into a dictionary
    ciName = 'usrdcwlc01'

    wlc = WlcAudit(ciName)
    command = 'show flexconnect group summary'
    results = wlc.runCommand(command)
    wlc.extractGroups(results)

    for FlexGroupName in wlcGroups['FlexGroupName'].keys():
        print wlcGroups['FlexGroupName'].keys()
        print "Working on: " + FlexGroupName
        # if there's no APs Joined in FlexGroup Name skip the group
        if wlcGroups['FlexGroupName'][FlexGroupName]['count'] > 0:
            print "FlexGroup count: " + str(wlcGroups['FlexGroupName'][FlexGroupName]['count'])
            command = 'show flexconnect group detail ' + FlexGroupName + ' aps'
            results = wlc.runCommand(command)

            # run the method to extract AP information: name, mac address
            print "getting list of APs: "
            wlc.getAPs(results, FlexGroupName)

            for apName in wlcGroups['FlexGroupName'][FlexGroupName]['apName'].keys():
                print "AP Name is: %s"%apName
                # run command to get CDP information
                command = 'show ap cdp neighbors ap-name ' + apName.strip()
                results = wlc.runCommand(command)
                wlc.get_cdpInfo(apName, FlexGroupName, results)

                # run command to get serial number and model number
                command = "show ap inventory " + apName
                results = wlc.runCommand(command)
                wlc.apInventoryInfo(apName, FlexGroupName, results)
                #print wlcGroups

    wlc.export_to_json()
    endTime = time.time()
    print "Script run for %d seconds"%(endTime - startTime)


if __name__ == '__main__':
    main()

