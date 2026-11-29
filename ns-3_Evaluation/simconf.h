/*
###############################################
# Author:                                     #
# kamran shafafi [kamran.shafafi@inesctec.pt] #
###############################################
*/

#include "json.hpp"
#include <ns3/wifi-module.h>
#include <ns3/mobility-module.h>
#include <ns3/internet-module.h>
#include <ns3/building.h>
#include <vector>
#include <string>
#include "ns3/packet-sink.h"
#include <ns3/log.h>
#include <ns3/core-module.h>
#include <ns3/node-container.h>
#include "ns3/network-module.h"
#include <ns3/buildings-module.h>
#include <ns3/mobility-building-info.h>
#include <ns3/buildings-helper.h>
#include <ns3/buildings-channel-condition-model.h>
#include <ns3/itu-r-1411-los-propagation-loss-model.h>
#include <ns3/itu-r-1411-nlos-over-rooftop-propagation-loss-model.h>
#include "ns3/flow-monitor-module.h"

namespace ns3
{

  using json = nlohmann::json;

  /**
   * @brief Configures the mobility model for each node throughout the simulation.
   * @param config the json object that contains config values.
   * @param nodes the node container to install the applications.
   * @param interfaces the ipv4 interface container to retrief the IPv4 addresses.
   */
  Ptr<PacketSink> configApps(json config, NodeContainer nodes, Time start, Time stop, Ipv4InterfaceContainer interfaces);

  /**
   * @brief Implementation of the Building in the scenario.
   * @param config the json object that contains config values.
   */
  std::vector<Ptr<Building>> BuildingImplement(json config);

  /**
   * @brief Configures the mobility model for each node throughout the simulation.
   * @param config the json object that contains config values.
   */
  void configUEMobility(json config);

  /**
   * @brief Configures the initial nodes position according to the json config file.
   * @warning this function uses for configure or install constante mobility model.
   * @param config the json object that contains config values.
   * @param nodes the node container to install the applications.
   * @param nodeType the type of node is it UE or UAV.
   * @return The configured mobilityhelper.
   */
  void configUAVPosition(json config, int xPosition, int yPosition, int zPosition);

  /**
   * @brief Configures WiFi parameters such as standard and Rate Adaptation Algorithm.
   * @param config the json object that contains config values.
   * @return The configured WifiHelper.
   */
  WifiHelper configWifi(json config);

  /**
   * @brief Configures multiple WiFi Phy parameters.
   * @param config the json object that contains config values.
   * @param freqMHz The configured channel frequency.
   * @return The configured YansWifiPhyHelper.
   */
  YansWifiPhyHelper configWifiPhy(json config);

  /**
   * @brief Configures AdHocWiFiMac default parameters and enables/disables Frame Aggregation.
   * @param config the json object that contains config values.
   * @return The configured WifiMacHelper.
   */
  WifiMacHelper configWifiMac(json config);
  /**
   * @brief Opens and returns the json object of the /fw-phd/config/config.json file.
   * @return the json object.
   */
  json SetupJsonConfig();
  std::vector<std::string> ListOfLoS(json config);
  int NumOfLoS(json config);
  std::vector<double> NLoSLoss(json config);
  std::vector<double> LoSLoss(json config);
  Ptr<YansWifiChannel> wifiChannelLoS(json config);
  Ptr<YansWifiChannel> wifiChannelNLoS(json config);
  Ptr<ItuR1411LosPropagationLossModel> lossModelLoS(json config);
  Ptr<ItuR1411NlosOverRooftopPropagationLossModel> lossModelNLoS(json config);
  void SetTxPower(int nodeID, double value);
  uint64_t determineWifiChannelFrequencyHz(json config);
  void CalculateThroughput(Ptr<PacketSink> &sink, double &lastTotalRx, Time AppStart);
  void PrintFlowMonitorResults(FlowMonitorHelper &flowMonitorHelper, std::ostream &os);
  bool inline IsOstreamStdClog(const std::ostream &os);
  void SetRandomSeed(int run);

} // namespace ns3