/*
###############################################
# Author:                                     #
# kamran shafafi [kamran.shafafi@inesctec.pt] #
###############################################
*/

#include "json.hpp"
#include "simconf.h"
#include "simlogs.h"
#include <ns3/network-module.h>
#include <ns3/wifi-module.h>
#include <ns3/internet-module.h>
#include <ns3/flow-monitor-module.h>
#include <ns3/core-module.h>
#include <ns3/opengym-module.h>
#include <ns3/ns3-ai-module.h>
#include <ns3/core-module.h>
#include "ns3/packet-sink.h"
#include "ns3/timestamp-tag.h"
#include "ns3/flow-monitor-module.h"

using namespace ns3;
using json = nlohmann::json;
NS_LOG_COMPONENT_DEFINE("sim");
Ptr<PacketSink> sink;
double lastTotalRx = 0;
double txBytesCounter = 0;
Time delayCounter;
double rxByteCounter = 0;

int main(int argc, char **argv)
{
    // Loop for 20 simulation runs
    for (int run = 1; run <= 30; ++run)
    {
        // Set the random number generator seed for reproducibility
        SetRandomSeed(run);
        json config = SetupJsonConfig();
        std::cout << "lasttotalRx............" << lastTotalRx << std::endl;
        configLogs(config, "sim");
        configLogs(config, "simconf");
        NS_LOG_INFO("INFO: Starting NS-3 Simulation configuration...");

        json defaultValues = config["ns3Sim"]["defaultValues"];
        json configSim = config["ns3Sim"]["configSim"];
        std::string path = configSim["path"].get<std::string>();

        // all network Nodes
        NodeContainer UEUAV;
        UEUAV.Create(defaultValues["UENodes"].size() + defaultValues["UAVNodes"].size());

        // config Mobility
        configUEMobility(config);

        int xPosition = defaultValues["UAVNodes"][0]["positionVector"][0].get<int32_t>();
        int yPosition = defaultValues["UAVNodes"][0]["positionVector"][1].get<int32_t>();
        int zPosition = defaultValues["UAVNodes"][0]["positionVector"][2].get<int32_t>();

        configUAVPosition(config, xPosition, yPosition, zPosition);

        // Buildings
        std::vector<Ptr<Building>> buildings = BuildingImplement(config);

        WifiHelper wifi;
        wifi = configWifi(config);

        YansWifiPhyHelper wifiPhy;
        wifiPhy = configWifiPhy(config);

        WifiMacHelper wifiMac;
        wifiMac = configWifiMac(config);

        NetDeviceContainer devices;
        devices = wifi.Install(wifiPhy, wifiMac, UEUAV);

        InternetStackHelper internet;
        internet.Install(UEUAV);

        Ipv4AddressHelper ipv4;
        ipv4.SetBase("10.0.0.0", "255.255.255.0");

        Ipv4InterfaceContainer interfaces;
        interfaces = ipv4.Assign(devices);

        bool allZero = true;
        int nLoS = NumOfLoS(config);
        std::vector<double> LoSLossList = LoSLoss(config);
        std::vector<double> NLoSLossList = NLoSLoss(config);
        std::vector<std::string> LoSList = ListOfLoS(config);

        for (const auto &elem : LoSList)
        {
            if (elem == "1")
            {
                allZero = false;
                break;
            }
        }
        for (size_t i = 0; i < LoSList.size(); ++i)
        {
            if (LoSList[i] == "0" && !allZero)
            {
                Ptr<Node> node = UEUAV.Get(i + 1);
                double txpower = defaultValues["txpower"].get<double>() - NLoSLossList[i] + LoSLossList[i];
                std::cout << "Calculated loss of link " << i << " is: " << txpower << std::endl;
                SetTxPower(node->GetId(), txpower);
                std::cout << "txpower correction with ue # " << i << " was applied. " << std::endl;
            }
        }

        for (uint32_t i = 0; i < NodeList::GetNNodes(); ++i)
        {
            Ptr<Node> node = NodeList::GetNode(i);
            if (node)
            {
                Ptr<NetDevice> device = node->GetDevice(0); // Assuming one device per node for simplicity
                if (device)
                {
                    if (device->GetInstanceTypeId() == WifiNetDevice::GetTypeId())
                    {
                        Ptr<WifiNetDevice> wifiDevice = DynamicCast<WifiNetDevice>(device);
                        Ptr<WifiPhy> wifiPhy = wifiDevice->GetPhy();
                        double txPowerDbm = wifiPhy->GetTxPowerStart();
                        std::cout << "Node " << i << " TX Power: " << txPowerDbm << " dBm" << std::endl;
                    }
                    // Add conditions for other types of devices as needed
                }
            }
        }

        Time AppStart = Seconds(config["ns3Sim"]["defaultValues"]["AppStart"].get<double>());
        Time AppStop = Seconds(config["ns3Sim"]["defaultValues"]["simDuration"].get<double>());
        Time Simulation_Stop_Time = Seconds(config["ns3Sim"]["defaultValues"]["SimulationStopTime"].get<double>());

        sink = configApps(config, UEUAV, AppStart, AppStop, interfaces);

        // Configure Flow Monitor
        FlowMonitorHelper flowMonitorHelper;
        flowMonitorHelper.SetMonitorAttribute("StartTime", TimeValue(AppStart)); // The FlowMonitor should start monitoring when the network is stabilized (i.e., in steady-state regime)
        Ptr<FlowMonitor> flowMonitor = flowMonitorHelper.InstallAll();

        NS_LOG_INFO("INFO: NS-3 Simulation configuration... Ok!");
        NS_LOG_INFO("INFO: Starting Simulation.");

        Simulator::Schedule(AppStop, &CalculateThroughput, sink, lastTotalRx, AppStart);

        Simulator::Stop(Simulation_Stop_Time);
        Simulator::Run();

        // Print Flow Monitor Results
        flowMonitor->CheckForLostPackets();

        flowMonitor->SerializeToXmlFile(("scratch/flow.xml"), false, false);
        PrintFlowMonitorResults(flowMonitorHelper, std::cout);

        NS_LOG_INFO("INFO: Finishing Simulation.");
        Simulator::Destroy();
    }
    return 0;
}
