#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/wifi-module.h"
#include "ns3/mobility-module.h"
#include "ns3/applications-module.h"
#include "ns3/olsr-helper.h"

#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <map>
#include <iomanip>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE("UMAPEMessages");

// ----------------------------------------------------
// GLOBAL EXPERIMENT DATA
// ----------------------------------------------------

struct MessageStats
{
    std::string name;
    std::string sender;
    std::string receiver;
    uint32_t size = 0;
    bool sent = false;
    bool received = false;
    bool matched = false;
    double delayMs = 0.0;
};

std::map<std::string, MessageStats> g_stats;
std::map<std::string, Time> g_sendTimes;

Time g_firstSendTime;
Time g_lastReceiveTime;

bool g_hasFirstSendTime = false;
bool g_hasLastReceiveTime = false;
// ----------------------------------------------------
// LOAD BINARY PAYLOAD
// ----------------------------------------------------

std::vector<uint8_t>
LoadPayload(const std::string& path)
{
    std::ifstream file(path, std::ios::binary);

    if (!file)
    {
        NS_FATAL_ERROR("Cannot open payload: " << path);
    }

    return std::vector<uint8_t>(
        std::istreambuf_iterator<char>(file),
        std::istreambuf_iterator<char>()
    );
}

// ----------------------------------------------------
// UDP RECEIVER APPLICATION
// ----------------------------------------------------

class UmapeReceiver : public Application
{
public:
    void Setup(
        uint16_t port,
        const std::string& messageName,
        const std::vector<uint8_t>& expected)
    {
        m_port = port;
        m_name = messageName;
        m_expected = expected;
    }

private:
    void StartApplication() override
    {
        m_socket = Socket::CreateSocket(
            GetNode(),
            UdpSocketFactory::GetTypeId()
        );

        InetSocketAddress local(
            Ipv4Address::GetAny(),
            m_port
        );

        if (m_socket->Bind(local) != 0)
        {
            NS_FATAL_ERROR("Receiver bind failed on port " << m_port);
        }

        m_socket->SetRecvCallback(
            MakeCallback(&UmapeReceiver::ReceivePacket, this)
        );
    }

    void StopApplication() override
    {
        if (m_socket)
        {
            m_socket->Close();
            m_socket = nullptr;
        }
    }

    void ReceivePacket(
        Ptr<Socket> socket)
    {
        Address from;

        Ptr<Packet> packet;

        while ((packet = socket->RecvFrom(from)))
        {
            uint32_t size = packet->GetSize();

            std::vector<uint8_t> received(size);

            packet->CopyData(received.data(), size);

            bool matched = (received == m_expected);

            g_stats[m_name].received = true;
            g_stats[m_name].matched = matched;
	    g_lastReceiveTime = Simulator::Now();
	    g_hasLastReceiveTime = true;

            if (g_sendTimes.find(m_name) != g_sendTimes.end())
            {
                g_stats[m_name].delayMs =
                    (Simulator::Now() - g_sendTimes[m_name])
                    .GetSeconds() * 1000.0;
            }

            std::cout
                << "\n[RECEIVED] " << m_name
                << " | Bytes: " << size
                << " | Payload match: "
                << (matched ? "YES" : "NO")
                << " | Delay: "
                << g_stats[m_name].delayMs
                << " ms\n";
        }
    }

    Ptr<Socket> m_socket;
    uint16_t m_port;
    std::string m_name;
    std::vector<uint8_t> m_expected;
};

// ----------------------------------------------------
// UDP SENDER APPLICATION
// ----------------------------------------------------

class UmapeSender : public Application
{
public:
    void Setup(
        Ipv4Address destination,
        uint16_t port,
        const std::string& messageName,
        const std::vector<uint8_t>& payload,
        Time sendTime)
    {
        m_destination = destination;
        m_port = port;
        m_name = messageName;
        m_payload = payload;
        m_sendTime = sendTime;
    }

private:
    void StartApplication() override
    {
        m_socket = Socket::CreateSocket(
            GetNode(),
            UdpSocketFactory::GetTypeId()
        );

        m_socket->Connect(
            InetSocketAddress(m_destination, m_port)
        );

        Simulator::Schedule(
            m_sendTime,
            &UmapeSender::SendMessage,
            this
        );
    }

    void SendMessage()
    {
        Ptr<Packet> packet = Create<Packet>(
            m_payload.data(),
            m_payload.size()
        );

        int result = m_socket->Send(packet);

        if (result < 0)
        {
            std::cerr << "Send failed for " << m_name << "\n";
            return;
        }

        g_sendTimes[m_name] = Simulator::Now();

	if (!g_hasFirstSendTime)
	{
	    g_firstSendTime = Simulator::Now();
	    g_hasFirstSendTime = true;
	}

	g_stats[m_name].sent = true;

        std::cout
            << "\n[SENT] " << m_name
            << " | Bytes: " << m_payload.size()
            << " | Time: "
            << Simulator::Now().GetSeconds()
            << " seconds\n";
    }

    void StopApplication() override
    {
        if (m_socket)
        {
            m_socket->Close();
            m_socket = nullptr;
        }
    }

    Ptr<Socket> m_socket;
    Ipv4Address m_destination;
    uint16_t m_port;
    std::string m_name;
    std::vector<uint8_t> m_payload;
    Time m_sendTime;
};

// ----------------------------------------------------
// INSTALL RECEIVER
// ----------------------------------------------------

void
InstallReceiver(
    Ptr<Node> node,
    uint16_t port,
    const std::string& name,
    const std::vector<uint8_t>& payload)
{
    Ptr<UmapeReceiver> receiver =
        CreateObject<UmapeReceiver>();

    receiver->Setup(port, name, payload);

    node->AddApplication(receiver);

    receiver->SetStartTime(Seconds(1.0));
    receiver->SetStopTime(Seconds(29.0));
}

// ----------------------------------------------------
// INSTALL SENDER
// ----------------------------------------------------

void
InstallSender(
    Ptr<Node> node,
    Ipv4Address destination,
    uint16_t port,
    const std::string& name,
    const std::string& senderRole,
    const std::string& receiverRole,
    const std::vector<uint8_t>& payload,
    double sendTime)
{
    g_stats[name].sender = senderRole;
    g_stats[name].receiver = receiverRole;
    Ptr<UmapeSender> sender =
        CreateObject<UmapeSender>();

    sender->Setup(
        destination,
        port,
        name,
        payload,
        Seconds(sendTime)
    );

    node->AddApplication(sender);

    sender->SetStartTime(Seconds(16.0));
    sender->SetStopTime(Seconds(28.0));
}

// ----------------------------------------------------
// MAIN SIMULATION
// ----------------------------------------------------

int main(int argc, char* argv[])
{
    double simulationTime = 30.0;
    double distance = 50.0;
    uint32_t seed = 12345;
    uint64_t run = 1;

    std::string payloadDir =
        "/home/joynur-rahman/umape_implementation/"
        "ns3_integration/results/payloads";

    std::string resultFile =
        "/home/joynur-rahman/umape_implementation/"
        "ns3_integration/results/umape_ns3_network.csv";

    CommandLine cmd(__FILE__);

    cmd.AddValue("simulationTime", "Simulation duration", simulationTime);
    cmd.AddValue("distance", "Distance between nodes", distance);
    cmd.AddValue("payloadDir", "UMAPE binary payload directory", payloadDir);
    cmd.AddValue("resultFile", "Output CSV path", resultFile);
    cmd.AddValue("seed", "Random seed", seed);
    cmd.AddValue("run", "Random run number", run);

    cmd.Parse(argc, argv);

    // Configure NS-3 random streams before creating simulation objects.
    RngSeedManager::SetSeed(seed);
    RngSeedManager::SetRun(run);

    std::cout << "Random seed: " << seed
              << " | Run: " << run << std::endl;
    // 1. LOAD MESSAGES

    std::map<std::string, std::vector<uint8_t>> payloads;

    for (const std::string name : {"M1", "M2", "M3", "M4"})
    {
        payloads[name] = LoadPayload(
            payloadDir + "/" + name + ".bin"
        );

        g_stats[name].name = name;
        g_stats[name].size = payloads[name].size();

        std::cout << name << " loaded: "
                  << payloads[name].size()
                  << " bytes\n";
    }

    // 2. CREATE NODES

    NodeContainer nodes;
    nodes.Create(3);

    Ptr<Node> vehicle = nodes.Get(0);
    Ptr<Node> uav = nodes.Get(1);
    Ptr<Node> rsu = nodes.Get(2);

    // 3. WIFI

    WifiHelper wifi;
    wifi.SetStandard(WIFI_STANDARD_80211g);

    YansWifiChannelHelper channel =
        YansWifiChannelHelper::Default();

    channel.AddPropagationLoss(
        "ns3::RangePropagationLossModel",
        "MaxRange",
        DoubleValue(60.0)
    );

    YansWifiPhyHelper phy;
    phy.SetChannel(channel.Create());

    WifiMacHelper mac;
    mac.SetType("ns3::AdhocWifiMac");

    NetDeviceContainer devices =
        wifi.Install(phy, mac, nodes);

    // 4. MOBILITY

    MobilityHelper mobility;

    Ptr<ListPositionAllocator> positions =
        CreateObject<ListPositionAllocator>();

    positions->Add(Vector(0.0, 0.0, 0.0));
    positions->Add(Vector(distance, 0.0, 0.0));
    positions->Add(Vector(2.0 * distance, 0.0, 0.0));

    mobility.SetPositionAllocator(positions);

    mobility.SetMobilityModel(
        "ns3::ConstantPositionMobilityModel"
    );

    mobility.Install(nodes);

    // 5. OLSR

    OlsrHelper olsr;

    Ipv4ListRoutingHelper list;
    list.Add(olsr, 10);

    InternetStackHelper internet;
    internet.SetRoutingHelper(list);
    internet.Install(nodes);

    // 6. IP ADDRESSES

    Ipv4AddressHelper address;

    address.SetBase(
        "10.1.1.0",
        "255.255.255.0"
    );

    Ipv4InterfaceContainer interfaces =
        address.Assign(devices);

    Ipv4Address vehicleAddress = interfaces.GetAddress(0);
    Ipv4Address uavAddress = interfaces.GetAddress(1);
    Ipv4Address rsuAddress = interfaces.GetAddress(2);

    std::cout << "\nVehicle: " << vehicleAddress
              << "\nUAV: " << uavAddress
              << "\nRSU: " << rsuAddress << "\n";

    // 7. RECEIVERS

    InstallReceiver(
        uav, 9001, "M1", payloads["M1"]
    );

    InstallReceiver(
        rsu, 9002, "M2", payloads["M2"]
    );

    InstallReceiver(
        uav, 9003, "M3", payloads["M3"]
    );

    InstallReceiver(
        vehicle, 9004, "M4", payloads["M4"]
    );

    // 8. SENDERS

    InstallSender(
    	vehicle, uavAddress, 9001,
    	"M1", "Vehicle", "UAV", payloads["M1"], 1.0
    );

    InstallSender(
    	uav, rsuAddress, 9002,
    	"M2", "UAV", "RSU", payloads["M2"], 3.0
    );

    InstallSender(
    	rsu, uavAddress, 9003,
    	"M3", "RSU", "UAV", payloads["M3"], 5.0
    );

    InstallSender(
    	uav, vehicleAddress, 9004,
    	"M4", "UAV", "Vehicle", payloads["M4"], 7.0
    );

    // 9. ROUTING TABLES

    Ptr<OutputStreamWrapper> routingStream =
        Create<OutputStreamWrapper>(&std::cout);

    Ipv4RoutingHelper::PrintRoutingTableAllAt(
        Seconds(15.0),
        routingStream
    );

    // 10. RUN

    std::cout << "\nStarting UMAPE message simulation...\n";

    Simulator::Stop(Seconds(simulationTime));
    Simulator::Run();

    // 11. RESULTS

    uint32_t totalTx = 0;
    uint32_t totalRx = 0;
    uint32_t totalMatched = 0;
    uint64_t totalBytes = 0;
    double totalDelay = 0.0;

    std::ofstream csv(resultFile);

    csv << "Message,Sender,Receiver,SizeBytes,"
        << "Sent,Received,PayloadMatch,DelayMs\n";

    std::cout << "\n========== UMAPE MESSAGE RESULTS ==========\n";

    for (auto& item : g_stats)
    {
        MessageStats& s = item.second;

        totalTx += s.sent ? 1 : 0;
        totalRx += s.received ? 1 : 0;
        totalMatched += s.matched ? 1 : 0;

        if (s.received)
        {
            totalBytes += s.size;
            totalDelay += s.delayMs;
        }

        std::cout
            << s.name
            << " | Size: " << s.size
            << " | Sent: " << s.sent
            << " | Received: " << s.received
            << " | Match: " << s.matched
            << " | Delay: " << s.delayMs << " ms\n";

        csv << s.name << ","
            << s.sender << ","
            << s.receiver << ","
            << s.size << ","
            << s.sent << ","
            << s.received << ","
            << s.matched << ","
            << s.delayMs << "\n";
    }

    double pdr = totalTx
        ? (double)totalRx / totalTx * 100.0
        : 0.0;

    double avgDelay = totalRx
        ? totalDelay / totalRx
        : 0.0;

    double measurementDuration = 0.0;

    if (g_hasFirstSendTime && g_hasLastReceiveTime)
    {
    	measurementDuration =
        	(g_lastReceiveTime - g_firstSendTime).GetSeconds();
    }

    double throughput = 0.0;

    if (measurementDuration > 0.0)
    {
    	throughput =
        	(totalBytes * 8.0) / measurementDuration / 1000000.0;
    }

    csv.close();

    std::cout << "\nTotal messages sent: " << totalTx
              << "\nTotal messages received: " << totalRx
              << "\nPayloads matched: " << totalMatched
              << "\nPDR: " << pdr << "%"
              << "\nAverage delay: " << avgDelay << " ms"
	      << "\nMeasurement duration: "
              << measurementDuration << " seconds"
              << "\nApplication payload throughput: "
              << throughput << " Mbps\n";

    std::cout << "\nCSV saved: " << resultFile << "\n";

    Simulator::Destroy();

    return 0;
}
