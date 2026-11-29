/*
###############################################
# Author:                                     #
# Kamran Shafafi [kamran.shafafi@inesctec.pt] #
###############################################
*/
#include <iostream>
#include <sstream>
#include <string>
#include "simconf.h"
#include "json.hpp"
#include <ns3/log.h>
#include "ns3/packet-sink.h"
#include <ns3/wifi-module.h>
#include <ns3/core-module.h>
#include <ns3/internet-module.h>
#include <ns3/applications-module.h>
#include <ns3/mobility-module.h>
#include <ns3/buildings-module.h>
#include <ns3/mobility-building-info.h>
#include <ns3/buildings-helper.h>
#include <ns3/buildings-channel-condition-model.h>
#include <ns3/itu-r-1411-los-propagation-loss-model.h>
#include <ns3/itu-r-1411-nlos-over-rooftop-propagation-loss-model.h>

namespace ns3
{
  NS_LOG_COMPONENT_DEFINE("simconf");
  using json = nlohmann::json;

  Ptr<PacketSink>
  configApps(json config, NodeContainer nodes, Time start, Time stop, Ipv4InterfaceContainer interfaces)
  {
    NS_LOG_INFO("INFO: Configuring Apps...");
    json defaultValues = config["ns3Sim"]["defaultValues"];
    std::string appType = config["ns3Sim"]["configSim"]["trafficProtocol"].get<std::string>();
    ApplicationContainer appContainertx, appContainerrx;
    json defaultValuesUE = config["ns3Sim"]["defaultValues"]["UENodes"];
    Ptr<PacketSink> sink;

    // static Ipv4InterfaceContainer localinterfaces = interfaces;

    if (appType == "tcp")
    {
      Config::SetDefault("ns3::TcpSocket::SegmentSize", UintegerValue(1400)); // 1448 tomaso
      PacketSinkHelper rx("ns3::TcpSocketFactory",
                          InetSocketAddress(Ipv4Address::GetAny(), 9)); // port number 9
      appContainerrx = rx.Install(nodes.Get(0));
      sink = StaticCast<PacketSink>(appContainerrx.Get(0));
    }
    else if (appType == "udp")
    {
      PacketSinkHelper rx("ns3::UdpSocketFactory",
                          InetSocketAddress(Ipv4Address::GetAny(), 9)); // port number 9
      appContainerrx = rx.Install(nodes.Get(0));
      sink = StaticCast<PacketSink>(appContainerrx.Get(0));
    }
    else
    {
      NS_LOG_ERROR("Unknown application type: " << appType);
      // Add appropriate error handling or set a default value for sink
    }

    if (appType == "tcp")
    {
      for (std::size_t j = 0; j < defaultValuesUE.size(); ++j)
      {
        BulkSendHelper tx("ns3::TcpSocketFactory",
                          InetSocketAddress(interfaces.GetAddress(0), 9));
        tx.SetAttribute(
            "MaxBytes",
            UintegerValue(0)); // Set the amount of data to send in bytes.  Zero is unlimited.
        appContainertx.Add(tx.Install(nodes.Get(j + 1)));
      }
    }
    else if (appType == "udp")
    {
      for (std::size_t j = 0; j < defaultValuesUE.size(); ++j)
      {
        OnOffHelper tx("ns3::UdpSocketFactory", InetSocketAddress(interfaces.GetAddress(0), 9)); // send to rx
        tx.SetAttribute("OnTime", StringValue("ns3::ConstantRandomVariable[Constant=1.0]"));
        tx.SetAttribute("OffTime", StringValue("ns3::ConstantRandomVariable[Constant=0.0]")); // allways ON
        tx.SetAttribute("PacketSize", UintegerValue(1400));
        tx.SetAttribute("DataRate", DataRateValue(DataRate(defaultValuesUE[j]["DataRate"].get<std::string>()))); // transmission data-rate for the UDP connection in Mbps for each tx nodes
        appContainertx.Add(tx.Install(nodes.Get(j + 1)));
      }
    }

    uint32_t nApplicationsrx = appContainerrx.GetN();
    uint32_t nApplicationstx = appContainertx.GetN();

    NS_LOG_INFO("nApplicationsrx is: " << nApplicationsrx << ", and nApplicationstx is: " << nApplicationstx);

    // Define the start time
    Time startTime = start;
    // Print a notification when the application is about to start
    std::cout << "My application is starting at " << startTime.GetSeconds() << " seconds." << std::endl;

    // Start your application
    appContainertx.Start(startTime);
    appContainerrx.Start(startTime);

    // Define the simulation duration based on the configuration
    // Time stopTime = Now + decision_interval;
    Time stopTime = stop;
    std::cout << "My application is stoping at " << stopTime.GetSeconds() << " seconds." << std::endl;

    // Stop your application after the defined simulation duration
    appContainertx.Stop(stopTime);
    appContainerrx.Stop(stopTime);

    NS_LOG_INFO("INFO: Configuring Apps... Ok!");
    return sink;
  }

  std::vector<Ptr<Building>>
  BuildingImplement(json config)
  {
    NS_LOG_INFO("INFO: Implementation Buildings...");
    json BuildingsCord = config["ns3Sim"]["defaultValues"]["Buildings"];
    std::vector<Ptr<Building>> buildings;

    for (std::size_t i = 0; i < BuildingsCord.size(); ++i)
    {
      Ptr<Building> b = CreateObject<Building>();
      buildings.push_back(b);
      b->SetBoundaries(Box(BuildingsCord[i]["BuildingPosition"][0].get<double>(), BuildingsCord[i]["BuildingPosition"][1].get<double>(), BuildingsCord[i]["BuildingPosition"][2].get<double>(), BuildingsCord[i]["BuildingPosition"][3].get<double>(), BuildingsCord[i]["BuildingPosition"][4].get<double>(), BuildingsCord[i]["BuildingPosition"][5].get<double>()));
      b->SetBuildingType(Building::Residential);
      b->SetExtWallsType(Building::ConcreteWithWindows);
      b->SetNFloors(BuildingsCord[i]["BuildingPosition"][6].get<uint8_t>());
      b->SetNRoomsX(BuildingsCord[i]["BuildingPosition"][4].get<uint8_t>());
      b->SetNRoomsY(BuildingsCord[i]["BuildingPosition"][8].get<uint8_t>());
    }
    NS_LOG_INFO("INFO: Implementation Buildings...OK!");
    return buildings;
  }

  void
  configUEMobility(json config)
  {
    NS_LOG_INFO("INFO: Configuring the UEs Mobility...");
    json configSim = config["ns3Sim"]["configSim"];
    json defaultValuesUE = config["ns3Sim"]["defaultValues"]["UENodes"];
    NodeContainer nodes = NodeContainer::GetGlobal();
    std::string mobilityModel = configSim["mobilityModel"].get<std::string>();

    if (mobilityModel == "const")
      NS_LOG_INFO("INFO: the mobility of the scenario is constant...");
    {
      Ptr<MobilityModel> mobility{};
      Ptr<MobilityBuildingInfo> buildingInfo = CreateObject<MobilityBuildingInfo>();
      for (std::size_t i = 0; i < defaultValuesUE.size(); ++i)
      {
        NS_LOG_INFO("Positioning Node UE: " << i << " ...");
        mobility = CreateObject<ConstantPositionMobilityModel>();

        mobility->SetPosition(Vector(defaultValuesUE[i]["positionVector"][0].get<double>(),   // x
                                     defaultValuesUE[i]["positionVector"][1].get<double>(),   // y
                                     defaultValuesUE[i]["positionVector"][2].get<double>())); // z

        nodes.Get(i + 1)->AggregateObject(mobility);

        std::cout << "The position of UE #" << i << " is: " << nodes.Get(i + 1)->GetObject<MobilityModel>()->GetPosition() << std::endl;

        BuildingsHelper::Install(nodes.Get(i + 1));
      }
      buildingInfo->MakeConsistent(mobility);
      NS_LOG_INFO("INFO: Configuring the UEs Mobility... Ok!");
    }
    return;
  }

  void
  configUAVPosition(json config, int xPosition, int yPosition, int zPosition)
  {
    NS_LOG_INFO("INFO: Configuring the positions of UAV ...");

    NodeContainer nodes = NodeContainer::GetGlobal();
    Ptr<MobilityBuildingInfo> buildingInfo = CreateObject<MobilityBuildingInfo>();
    Ptr<MobilityModel> mobility = CreateObject<ConstantPositionMobilityModel>();

    mobility->SetPosition(Vector(xPosition,   // x
                                 yPosition,   // y
                                 zPosition)); // z

    nodes.Get(0)->AggregateObject(mobility);

    std::cout << "The new position of UAV is: " << nodes.Get(0)->GetObject<MobilityModel>()->GetPosition() << std::endl;

    BuildingsHelper::Install(nodes.Get(0));
    buildingInfo->MakeConsistent(mobility);

    // mobility.SetPositionAllocator(positionAlloc);
    NS_LOG_INFO("INFO: Configuring the positions of UAV ... Ok!");
    return;
  }

  WifiHelper
  configWifi(json config)
  {
    NS_LOG_INFO("INFO: Configuring Wifi...");

    WifiHelper wifi;

    json configSim = config["ns3Sim"]["configSim"];
    std::string wifiStandard = configSim["wifiStandard"].get<std::string>();
    std::string RemotStationManager = configSim["RemotStManager"].get<std::string>();
    std::vector<std::string> dataRates;

    if (wifiStandard == "WIFI_STANDARD_80211n")
    {
      dataRates = configSim["htDataRates"]; // define datarates   HT->11n VHT->11ac
      wifi.SetStandard(WIFI_STANDARD_80211n);
    }
    else if (wifiStandard == "WIFI_STANDARD_80211ac")
    {
      dataRates = configSim["vhtDataRates"]; // define datarates   HT->11n VHT->11ac
      wifi.SetStandard(WIFI_STANDARD_80211ac);
    }

    if (RemotStationManager == "min")
      wifi.SetRemoteStationManager("ns3::MinstrelHtWifiManager");
    else if (RemotStationManager == "id")
      wifi.SetRemoteStationManager("ns3::IdealWifiManager");

    else if (RemotStationManager == "fixed")
    {
      std::string dataRateStr = dataRates.at(configSim["fixedMCS"].get<double>());
      wifi.SetRemoteStationManager("ns3::ConstantRateWifiManager", "DataMode",
                                   StringValue(dataRateStr), "ControlMode",
                                   StringValue(dataRateStr));
    }
    NS_LOG_INFO("INFO: Configuring Wifi... Ok!");
    return wifi;
  }

  YansWifiPhyHelper
  configWifiPhy(json config)
  {
    NS_LOG_INFO("INFO: Configuring WifiPhy...");
    json defaultValues = config["ns3Sim"]["defaultValues"];
    YansWifiPhyHelper wifiPhy;

    int channelBW = defaultValues["channelBW"].get<uint32_t>();
    int GuardInterval = defaultValues["GuardInterval"].get<uint32_t>();
    Time guardInterval = NanoSeconds(GuardInterval);

    uint64_t frequency = determineWifiChannelFrequencyHz(config);

    double freqMHz = frequency / 1e6;
    int CHANNEL_NUMBER = defaultValues["wifiChannelNumber"].get<uint32_t>();

    wifiPhy.Set("Frequency", UintegerValue(freqMHz));      // https://en.wikipedia.org/wiki/List_of_WLAN_channels
    wifiPhy.Set("ChannelWidth", UintegerValue(channelBW)); // MHz || 20 -> 5180 || 40 -> 5230 || 80 -> 5290 || 160 ->5250
    Config::Set("/NodeList/*/DeviceList/*/F/Phy/GuardInterval", TimeValue(guardInterval));
    wifiPhy.Set("ChannelNumber", UintegerValue(CHANNEL_NUMBER));
    wifiPhy.SetPcapDataLinkType(YansWifiPhyHelper::DLT_IEEE802_11_RADIO);
    wifiPhy.SetErrorRateModel("ns3::YansErrorRateModel");

    // wifiPhy.SetErrorRateModel("ns3::NistErrorRateModel"); // just to make sure NistError is selected
    // ns-3 supports RadioTap and Prism tracing extensions for 802.11

    wifiPhy.Set("RxGain", DoubleValue(defaultValues["antennaGain"].get<double>()));   // dBi
    wifiPhy.Set("TxGain", DoubleValue(defaultValues["antennaGain"].get<double>()));   // dBi
    wifiPhy.Set("TxPowerStart", DoubleValue(defaultValues["txpower"].get<double>())); // dBm = 100mW
    wifiPhy.Set("TxPowerEnd", DoubleValue(defaultValues["txpower"].get<double>()));   // dBm = 100mW

    int nLoS = NumOfLoS(config);

    Ptr<YansWifiChannel> wifiChannel{};

    if (nLoS) //  have LOS
    {
      wifiChannel = wifiChannelLoS(config);
    }
    else // none LoS
    {
      wifiChannel = wifiChannelNLoS(config);
    }

    wifiPhy.SetChannel(wifiChannel);

    NS_LOG_INFO("INFO: Configuring WifiPhy... Ok!");
    return wifiPhy;
  }

  WifiMacHelper
  configWifiMac(json config)
  {

    NS_LOG_INFO("INFO: Configuring WifiMac...");
    WifiMacHelper wifiMac;

    Ssid ssid = Ssid("UEUAV");
    wifiMac.SetType("ns3::AdhocWifiMac", "QosSupported", BooleanValue(true), "Ssid", SsidValue(ssid));

    NS_LOG_INFO("INFO: Configuring WifiMac... Ok!");
    return wifiMac;
  }
  json SetupJsonConfig()
  {
    json jsonConfig;
    std::ifstream i;
    i.open("scratch/uav-dynamicandvision-positioning/input.json");
    if (i)
      i >> jsonConfig;
    else
    {
      std::cout << "Error: Config file could not be opened! \n";
      exit(1);
    }

    return jsonConfig;
  }

  int NumOfLoS(json config)
  {
    NS_LOG_INFO("INFO: checking the Number of LoS...");
    uint32_t nLos{};
    std::vector<std::string> LoSList = ListOfLoS(config);

    for (const auto &elem : LoSList)
    {
      if (elem == "1")
      {
        ++nLos;
      }
    }
    std::cout << "the number of LoS = " << nLos << std::endl;
    NS_LOG_INFO("INFO: checking the Number of LoS...ok!");
    return nLos;
  }
  std::vector<std::string> ListOfLoS(json config)
  {
    NS_LOG_INFO("INFO: checking the List of LoS...");

    Ptr<BuildingsChannelConditionModel> condModel = CreateObject<BuildingsChannelConditionModel>();

    json defaultValuesUAV = config["ns3Sim"]["defaultValues"]["UAVNodes"];
    json defaultValuesUE = config["ns3Sim"]["defaultValues"]["UENodes"];
    NodeContainer nodes = NodeContainer::GetGlobal();
    std::vector<std::string> LoSList;
    Ptr<ChannelCondition> cond{};

    // uint32_t nLos{};
    Ptr<MobilityModel> ap{};
    Ptr<MobilityModel> ue{};
    for (std::size_t i = 0; i < defaultValuesUAV.size(); ++i)
    {
      ap = nodes.Get(i)->GetObject<ConstantPositionMobilityModel>(
          ConstantPositionMobilityModel::GetTypeId());
      for (std::size_t j = 0; j < defaultValuesUE.size(); ++j)
      {
        ue = nodes.Get(j + 1)->GetObject<ConstantPositionMobilityModel>(
            ConstantPositionMobilityModel::GetTypeId());
        cond = condModel->GetChannelCondition(ap, ue);
        std::cout << "Channel between the AP # " << i << " and the UE #" << j
                  << " is: " << cond->GetLosCondition() << std::endl;
        LoSList.push_back(std::to_string(!cond->GetLosCondition()));
      }
    }
    NS_LOG_INFO("INFO: checking the List of LoS...Ok!");
    return LoSList;
  }
  std::vector<double> NLoSLoss(json config)
  {
    NS_LOG_INFO("INFO: calculationg the NLoS psth loss for all links...");
    json defaultValuesUAV = config["ns3Sim"]["defaultValues"]["UAVNodes"];
    json defaultValuesUE = config["ns3Sim"]["defaultValues"]["UENodes"];
    NodeContainer nodes = NodeContainer::GetGlobal();
    Ptr<MobilityModel> ap{};
    Ptr<MobilityModel> ue{};

    Ptr<ItuR1411NlosOverRooftopPropagationLossModel> lossModel2 = lossModelNLoS(config);
    std::vector<double> NLoSLoss;
    for (std::size_t i = 0; i < defaultValuesUAV.size(); ++i)
    {
      ap = nodes.Get(i)->GetObject<ConstantPositionMobilityModel>(
          ConstantPositionMobilityModel::GetTypeId());
      for (std::size_t j = 0; j < defaultValuesUE.size(); ++j)
      {
        ue = nodes.Get(j + 1)->GetObject<ConstantPositionMobilityModel>(
            ConstantPositionMobilityModel::GetTypeId());
        double loss = lossModel2->GetLoss(ap, ue);

        NLoSLoss.push_back(loss);
        std::cout << "In NLoS Conditions Loss(AP, UE#" << j << "): " << loss << std::endl;
      }
    }
    NS_LOG_INFO("INFO: calculationg the NLoS psth loss for all links...Ok!");
    return NLoSLoss;
  }

  std::vector<double> LoSLoss(json config)
  {
    NS_LOG_INFO("INFO: calculationg the LoS psth loss for all links...");
    json defaultValuesUAV = config["ns3Sim"]["defaultValues"]["UAVNodes"];
    json defaultValuesUE = config["ns3Sim"]["defaultValues"]["UENodes"];
    NodeContainer nodes = NodeContainer::GetGlobal();
    Ptr<MobilityModel> ap{};
    Ptr<MobilityModel> ue{};

    Ptr<ItuR1411LosPropagationLossModel> lossModel1 = lossModelLoS(config);
    std::vector<double> LoSLoss;
    for (std::size_t i = 0; i < defaultValuesUAV.size(); ++i)
    {
      ap = nodes.Get(i)->GetObject<ConstantPositionMobilityModel>(
          ConstantPositionMobilityModel::GetTypeId());
      for (std::size_t j = 0; j < defaultValuesUE.size(); ++j)
      {
        ue = nodes.Get(j + 1)->GetObject<ConstantPositionMobilityModel>(
            ConstantPositionMobilityModel::GetTypeId());
        double loss = lossModel1->GetLoss(ap, ue);
        LoSLoss.push_back(loss);
        std::cout << "In LoS Condition Loss(AP, UE#" << j << "):" << loss << std::endl;
      }
    }
    NS_LOG_INFO("INFO: calculationg the LoS psth loss for all links...Ok!");
    return LoSLoss;
  }

  Ptr<ItuR1411LosPropagationLossModel> lossModelLoS(json config)
  {
    NS_LOG_INFO("INFO: LoS propagation loss model...");
    uint64_t frequency = determineWifiChannelFrequencyHz(config);
    Ptr<ItuR1411LosPropagationLossModel> lossModelLoS{CreateObject<ItuR1411LosPropagationLossModel>()};

    lossModelLoS->SetAttribute("Frequency", DoubleValue(frequency));
    NS_LOG_INFO("INFO: LoS propagation loss model...Ok and Propagation Loss Model is: ItuR1411LosPropagationLossModel !");
    return lossModelLoS;
  }

  Ptr<YansWifiChannel>
  wifiChannelLoS(json config)
  {
    NS_LOG_INFO("INFO: LoS wifi channel...");
    Ptr<YansWifiChannel> wifiChannel = CreateObject<YansWifiChannel>();
    Ptr<ConstantSpeedPropagationDelayModel> DelayLossModel =
        CreateObject<ConstantSpeedPropagationDelayModel>();
    wifiChannel->SetPropagationDelayModel(DelayLossModel);

    wifiChannel->SetPropagationLossModel(lossModelLoS(config));
    std::clog << "Propagation Loss Model is: ItuR1411LosPropagationLossModel" << std::endl;
    NS_LOG_INFO("INFO: LoS wifi channel...Ok!");
    return wifiChannel;
  }

  Ptr<ItuR1411NlosOverRooftopPropagationLossModel> lossModelNLoS(json config)
  {
    NS_LOG_INFO("INFO: NLoS propagation loss model...");
    uint64_t frequency = determineWifiChannelFrequencyHz(config);
    Ptr<ItuR1411NlosOverRooftopPropagationLossModel> lossModelNLoS{CreateObject<ItuR1411NlosOverRooftopPropagationLossModel>()};
    lossModelNLoS->SetAttribute("Frequency", DoubleValue(frequency));
    lossModelNLoS->SetAttribute("RooftopLevel", DoubleValue(20));
    lossModelNLoS->SetAttribute("Environment", StringValue("SubUrban"));
    lossModelNLoS->SetAttribute("StreetsOrientation", DoubleValue(45));
    lossModelNLoS->SetAttribute("CitySize", StringValue("Small"));
    lossModelNLoS->SetAttribute("BuildingSeparation", DoubleValue(100));
    lossModelNLoS->SetAttribute("BuildingsExtend", DoubleValue(10));
    lossModelNLoS->SetAttribute("StreetsWidth", DoubleValue(200));
    NS_LOG_INFO("INFO: NLoS propagation loss model...Ok and Propagation Loss Model is: ItuR1411NlosOverRooftopPropagationLossModel !");
    return lossModelNLoS;
  }

  Ptr<YansWifiChannel> wifiChannelNLoS(json config)
  {
    NS_LOG_INFO("INFO: NLoS wifi channel...");
    Ptr<YansWifiChannel> wifiChannel = CreateObject<YansWifiChannel>();
    Ptr<ConstantSpeedPropagationDelayModel> DelayLossModel =
        CreateObject<ConstantSpeedPropagationDelayModel>();
    wifiChannel->SetPropagationDelayModel(DelayLossModel);

    wifiChannel->SetPropagationLossModel(lossModelNLoS(config));
    std::clog << "Propagation Loss Model is: ItuR1411NlosOverRooftopPropagationLossModel" << std::endl;
    NS_LOG_INFO("INFO: NLoS wifi channel...Ok!");
    return wifiChannel;
  }
  void
  SetTxPower(int nodeID, double value)
  {
    std::ostringstream oss;
    oss << "/NodeList/" << nodeID << "/DeviceList/*/$ns3::WifiNetDevice/Phy/TxPowerStart";
    Config::Set(oss.str(), DoubleValue(value));

    oss.str("");
    oss.clear();

    oss << "/NodeList/" << nodeID << "/DeviceList/*/$ns3::WifiNetDevice/Phy/TxPowerEnd";
    Config::Set(oss.str(), DoubleValue(value));
  }
  uint64_t determineWifiChannelFrequencyHz(json config)
  {
    json configSim = config["ns3Sim"]["configSim"];
    std::string wifiStandard = configSim["wifiStandard"].get<std::string>();

    double wifiChannelNumber = config["ns3Sim"]["defaultValues"]["wifiChannelNumber"].get<double>();

    if (wifiStandard == "WIFI_STANDARD_80211b" || wifiStandard == "WIFI_STANDARD_80211g" ||
        wifiStandard == "WIFI_STANDARD_80211n")
      return ((2407 + 5 * wifiChannelNumber) * (1e6));
    else
      return ((5e3 + 5 * wifiChannelNumber) * (1e6));
  }
  void
  CalculateThroughput(Ptr<PacketSink> &sink, double &lastTotalRx, Time AppStart)
  {

    Time duration = MilliSeconds(1000);
    Time now = Simulator::Now(); /* Return the simulator's virtual time. */
    double cur = (sink->GetTotalRx() - lastTotalRx) * 8.0 /
                 (1e6 * (now.GetSeconds() - AppStart.GetSeconds())); /* Convert Application RX Packets to MBits. */
    std::ofstream OFS("scratch/result",
                      std::ios_base::app);

    if (OFS.is_open())
    {
      OFS << (sink->GetTotalRx() - lastTotalRx) << "\t" << now.GetSeconds() << "s: \t" << cur
          << " Mbit/s" << std::endl;
      OFS.close();
    }
    std::cout << sink->GetTotalRx() << "\t" << now.GetSeconds() << "s: \t" << cur << " Mbit/s"
              << std::endl;
    // lastTotalRx = sink->GetTotalRx();
    // Simulator::Schedule(duration, &CalculateThroughput);
    // Simulator::Schedule(duration, &CalculateThroughput, sink, lastTotalRx);
  }

  void PrintFlowMonitorResults(FlowMonitorHelper &flowMonitorHelper, std::ostream &os)
  {
    // ----- GET FLOW STATS ----- //
    Ptr<FlowMonitor> flowMonitor = flowMonitorHelper.GetMonitor();

    Ptr<Ipv4FlowClassifier> flowClassifier = DynamicCast<Ipv4FlowClassifier>(flowMonitorHelper.GetClassifier());
    FlowMonitor::FlowStatsContainer flowStatsContainer = flowMonitor->GetFlowStats();

    // ----- PRINT RESULTS ----- //
    // Create string stream
    std::stringstream ss;

    // Print header
    ss << "========== FLOW MONITOR ==========" << std::endl;
    ss << std::endl; // New line
    Time DelayAgg = Seconds(0);
    int nDelay = 0;
    for (std::map<FlowId, FlowMonitor::FlowStats>::const_iterator it = flowStatsContainer.begin(); it != flowStatsContainer.end(); it++)
    {
      FlowId flowId = it->first;
      FlowMonitor::FlowStats flowStats = it->second;

      Ipv4FlowClassifier::FiveTuple fiveTuple = flowClassifier->FindFlow(flowId);

      // ----- CALCULATE STATISTICS ----- //
      // Packet / bytes count
      uint32_t txPackets = flowStats.txPackets;
      uint32_t rxPackets = flowStats.rxPackets;

      uint64_t txBytes = flowStats.txBytes;
      uint64_t rxBytes = flowStats.rxBytes;

      // Throughput
      Time txDuration = flowStats.timeLastTxPacket - flowStats.timeFirstTxPacket;
      Time rxDuration = flowStats.timeLastRxPacket - flowStats.timeFirstRxPacket;

      double txBitrateMbps = NaN;
      double rxBitrateMbps = NaN;

      if (!txDuration.IsZero())
        txBitrateMbps = ((txBytes * 8.0) / txDuration.GetSeconds()) / 1e6;

      if (!rxDuration.IsZero())
        rxBitrateMbps = ((rxBytes * 8.0) / rxDuration.GetSeconds()) / 1e6;

      // Delay and jitter
      Time delayMean = Time(NaN);
      Time jitterMean = Time(NaN);

      if (rxPackets <= 0)
      {
        delayMean = Seconds(0);
        jitterMean = Seconds(0);
        ss << "No throughput for ----------------------------------------------------------------flow " << flowId << std::endl;
      }
      else
      {

        delayMean = flowStats.delaySum / rxPackets; // delayCount == rxPackets
        DelayAgg = DelayAgg + delayMean;
        nDelay += 1;
      }

      if (rxPackets > 0)
      {
        delayMean = flowStats.delaySum / rxPackets; // delayCount == rxPackets
        DelayAgg = DelayAgg + delayMean;
      }

      if (rxPackets > 1)
        jitterMean = flowStats.jitterSum / (rxPackets - 1); // jitterCount == rxPackets - 1 (because jitter is measured between packets => N-1)

      // Packet loss ratio
      uint32_t lostPackets = flowStats.lostPackets;
      double packetLossRatio = NaN;

      if (!(lostPackets == 0 && rxPackets == 0))
        packetLossRatio = (double)lostPackets / (rxPackets + lostPackets);

      // Forwarding
      uint32_t timesForwarded = flowStats.timesForwarded;
      double hopCountMean = NaN;

      if (rxPackets > 0)
        hopCountMean = ((double)timesForwarded / rxPackets) + 1;

      // ----- PRINT FLOW STATS ----- //
      ss << ">> FLOW " << flowId - 1 << " (" << fiveTuple.sourceAddress << ":" << fiveTuple.sourcePort << " -> " << fiveTuple.destinationAddress << ":" << fiveTuple.destinationPort << ")"
         << " [" << (fiveTuple.protocol == 6 ? "TCP" : (fiveTuple.protocol == 17 ? "UDP" : "N/A")) << "] " << std::endl;

      ss << "     Tx Packets: " << txPackets << " | Tx Bytes: " << txBytes << std::endl;
      ss << "     Rx Packets: " << rxPackets << " | Rx Bytes: " << rxBytes << std::endl;

      ss << "     Tx Offered: " << txBitrateMbps << " Mbps" << std::endl;
      ss << "     Rx Throughput: " << rxBitrateMbps << " Mbps" << std::endl;

      ss << "     Mean Delay: " << delayMean.GetSeconds() << std::endl;
      ss << "     Mean Jitter: " << jitterMean << std::endl;

      ss << "     Lost Packets: " << lostPackets << std::endl;
      ss << "     Packet Loss Ratio: " << packetLossRatio << std::endl;

      ss << "     Times Forwarded: " << timesForwarded << std::endl;
      ss << "     Mean Hop Count: " << hopCountMean << std::endl;
      ss << "     DelayAgg: " << DelayAgg.GetSeconds() << std::endl;

      for (uint32_t i = 0; i < flowStats.packetsDropped.size(); i++)
      {
        if (i == 0)
          ss << std::endl; // New line

        ss << "     Packet Dropped [ReasonCode " << i << "]: Packets: " << flowStats.packetsDropped[i] << " Bytes: " << flowStats.bytesDropped[i] << std::endl;
      }
      ss << std::endl
         << std::endl; // 2 new lines
    }
    ss << "nDelay = " << nDelay << "    Mean DelayAgg: " << DelayAgg.GetSeconds() / nDelay << std::endl;
    std::ofstream OFS("scratch/DelayAgg",
                      std::ios_base::app);
    if (OFS.is_open())
    {
      OFS << DelayAgg.GetSeconds() / nDelay << std::endl;
      OFS.close();
    }
    // Print final delimiter
    ss << "==================================" << std::endl;

    // ----- PRINT STRING STREAM TO CORRESPONDENT STREAM ----- //
    if (IsOstreamStdClog(os))
    {
      // Use NS_LOG_UNCOND() macro
      NS_LOG_UNCOND(std::endl
                    << ss.str());
    }
    else
    {
      // Use the provided ostream
      os << ss.str() << std::endl;
    }
  }
  bool inline IsOstreamStdClog(const std::ostream &os)
  {
    return (&os == &std::clog);
  }
  // Function to set random number generator seed based on run number
  void SetRandomSeed(int run)
  {
    // Use a constant seed value (e.g., 10) plus the run number
    int seed = 10 + run;
    RngSeedManager::SetSeed(seed);
  }
} // namespace ns3
