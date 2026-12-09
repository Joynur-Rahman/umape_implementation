#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/wifi-module.h"
#include "ns3/mobility-module.h"
#include "ns3/olsr-helper.h"

#include "umape-worker-client.h"

#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <map>
#include <iomanip>
#include <chrono>
#include <stdexcept>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE("UMAPENetworkCoupled");

struct StageStats
{
    std::string sender;
    std::string receiver;
    uint32_t size = 0;
    bool sent = false;
    bool received = false;
    double delayMs = 0.0;
};

class UMAPECoordinator : public Application
{
public:
    void Setup(
        Ptr<Node> vehicle,
        Ptr<Node> uav,
        Ptr<Node> rsu,
        Ipv4Address vehicleAddress,
        Ipv4Address uavAddress,
        Ipv4Address rsuAddress)
    {
        m_vehicle = vehicle;
        m_uav = uav;
        m_rsu = rsu;

        m_vehicleAddress = vehicleAddress;
        m_uavAddress = uavAddress;
        m_rsuAddress = rsuAddress;
    }

private:

    Ptr<Node> m_vehicle;
    Ptr<Node> m_uav;
    Ptr<Node> m_rsu;

    Ipv4Address m_vehicleAddress;
    Ipv4Address m_uavAddress;
    Ipv4Address m_rsuAddress;

    Ptr<Socket> m_vehicleRx;
    Ptr<Socket> m_uavRxM1;
    Ptr<Socket> m_uavRxM3;
    Ptr<Socket> m_rsuRx;

    Ptr<Socket> m_vehicleTx;
    Ptr<Socket> m_uavTxRSU;
    Ptr<Socket> m_uavTxVehicle;
    Ptr<Socket> m_rsuTx;

    UmapeWorkerClient m_worker;

    std::map<std::string, StageStats> m_stats;
    std::map<std::string, Time> m_sendTimes;

    Time m_firstSend;
    Time m_lastReceive;

    bool m_started = false;
    bool m_authenticated = false;
    bool m_failed = false;

    uint32_t m_totalBytes = 0;

    void StartApplication() override
    {
        std::cout << "\n[COORDINATOR] Initializing sockets...\n";

        if (!m_worker.Connect())
        {
            NS_FATAL_ERROR(
                "Cannot connect to Python worker at 127.0.0.1:8765"
            );
        }

        std::cout << "[COORDINATOR] Python worker connected.\n";

        // Vehicle receives M4.
        m_vehicleRx = Socket::CreateSocket(
            m_vehicle,
            UdpSocketFactory::GetTypeId()
        );

        if (m_vehicleRx->Bind(
                InetSocketAddress(Ipv4Address::GetAny(), 9004)) != 0)
        {
            NS_FATAL_ERROR("Vehicle receiver bind failed");
        }

        m_vehicleRx->SetRecvCallback(
            MakeCallback(&UMAPECoordinator::ReceiveM4, this)
        );

        // UAV receives M1.
        m_uavRxM1 = Socket::CreateSocket(
            m_uav,
            UdpSocketFactory::GetTypeId()
        );

        if (m_uavRxM1->Bind(
                InetSocketAddress(Ipv4Address::GetAny(), 9001)) != 0)
        {
            NS_FATAL_ERROR("UAV M1 receiver bind failed");
        }

        m_uavRxM1->SetRecvCallback(
            MakeCallback(&UMAPECoordinator::ReceiveM1, this)
        );

        // UAV receives M3.
        m_uavRxM3 = Socket::CreateSocket(
            m_uav,
            UdpSocketFactory::GetTypeId()
        );

        if (m_uavRxM3->Bind(
                InetSocketAddress(Ipv4Address::GetAny(), 9003)) != 0)
        {
            NS_FATAL_ERROR("UAV M3 receiver bind failed");
        }

        m_uavRxM3->SetRecvCallback(
            MakeCallback(&UMAPECoordinator::ReceiveM3, this)
        );

        // RSU receives M2.
        m_rsuRx = Socket::CreateSocket(
            m_rsu,
            UdpSocketFactory::GetTypeId()
        );

        if (m_rsuRx->Bind(
                InetSocketAddress(Ipv4Address::GetAny(), 9002)) != 0)
        {
            NS_FATAL_ERROR("RSU receiver bind failed");
        }

        m_rsuRx->SetRecvCallback(
            MakeCallback(&UMAPECoordinator::ReceiveM2, this)
        );

        // Vehicle -> UAV.
        m_vehicleTx = Socket::CreateSocket(
            m_vehicle,
            UdpSocketFactory::GetTypeId()
        );

        m_vehicleTx->Connect(
            InetSocketAddress(m_uavAddress, 9001)
        );

        // UAV -> RSU.
        m_uavTxRSU = Socket::CreateSocket(
            m_uav,
            UdpSocketFactory::GetTypeId()
        );

        m_uavTxRSU->Connect(
            InetSocketAddress(m_rsuAddress, 9002)
        );

        // UAV -> Vehicle.
        m_uavTxVehicle = Socket::CreateSocket(
            m_uav,
            UdpSocketFactory::GetTypeId()
        );

        m_uavTxVehicle->Connect(
            InetSocketAddress(m_vehicleAddress, 9004)
        );

        // RSU -> UAV.
        m_rsuTx = Socket::CreateSocket(
            m_rsu,
            UdpSocketFactory::GetTypeId()
        );

        m_rsuTx->Connect(
            InetSocketAddress(m_uavAddress, 9003)
        );

        m_stats["M1"].sender = "Vehicle";
        m_stats["M1"].receiver = "UAV";

        m_stats["M2"].sender = "UAV";
        m_stats["M2"].receiver = "RSU";

        m_stats["M3"].sender = "RSU";
        m_stats["M3"].receiver = "UAV";

        m_stats["M4"].sender = "UAV";
        m_stats["M4"].receiver = "Vehicle";

        // Allow OLSR to establish routes before authentication.
        Simulator::Schedule(
            Seconds(16.0),
            &UMAPECoordinator::StartAuthentication,
            this
        );
    }

    void StopApplication() override
    {
        m_worker.Close();

        CloseSocket(m_vehicleRx);
        CloseSocket(m_uavRxM1);
        CloseSocket(m_uavRxM3);
        CloseSocket(m_rsuRx);

        CloseSocket(m_vehicleTx);
        CloseSocket(m_uavTxRSU);
        CloseSocket(m_uavTxVehicle);
        CloseSocket(m_rsuTx);
    }

    void CloseSocket(Ptr<Socket>& socket)
    {
        if (socket)
        {
            socket->Close();
            socket = nullptr;
        }
    }

    void StartAuthentication()
    {
        if (m_failed)
            return;

        try
        {
            std::cout << "\n========== STARTING UMAPE ==========\n";

            std::string response = m_worker.Request("START");

            CheckWorkerResponse(response);

            if (UmapeWorkerClient::GetJsonString(
                    response, "message") != "M1")
            {
                throw std::runtime_error("Expected M1 from worker");
            }

            auto payload = UmapeWorkerClient::Base64Decode(
                UmapeWorkerClient::GetJsonString(
                    response, "payload")
            );

            SendMessage("M1", m_vehicleTx, payload);
            m_started = true;
        }
        catch (const std::exception& e)
        {
            Fail(e.what());
        }
    }

    void CheckWorkerResponse(const std::string& response)
    {
        if (!UmapeWorkerClient::IsOk(response))
        {
            throw std::runtime_error(
                "Python authentication rejected: " + response
            );
        }
    }

    void SendMessage(
        const std::string& name,
        Ptr<Socket> socket,
        const std::vector<uint8_t>& payload)
    {
        if (m_failed || m_authenticated)
            return;

        Ptr<Packet> packet = Create<Packet>(
            payload.data(),
            payload.size()
        );

        int result = socket->Send(packet);

        if (result < 0)
        {
            throw std::runtime_error("UDP send failed for " + name);
        }

        m_stats[name].sent = true;
        m_stats[name].size = payload.size();

        m_sendTimes[name] = Simulator::Now();

        if (name == "M1")
            m_firstSend = Simulator::Now();

        std::cout
            << "\n[SENT] " << name
            << " | " << payload.size()
            << " bytes"
            << " | " << Simulator::Now().GetSeconds()
            << " seconds\n";
    }

    std::vector<uint8_t> ReceivePayload(Ptr<Socket> socket)
    {
        Address from;
        Ptr<Packet> packet = socket->RecvFrom(from);

        if (!packet)
            throw std::runtime_error("Empty UDP packet");

        uint32_t size = packet->GetSize();

        if (size == 0)
            throw std::runtime_error("Zero-length UDP payload");

        std::vector<uint8_t> payload(size);

        packet->CopyData(payload.data(), size);

        return payload;
    }

    void RecordReception(const std::string& name, uint32_t size)
    {
        m_stats[name].received = true;

        m_stats[name].delayMs =
            (Simulator::Now() - m_sendTimes[name]).GetSeconds()
            * 1000.0;

        m_lastReceive = Simulator::Now();
        m_totalBytes += size;

        std::cout
            << "\n[RECEIVED] " << name
            << " | " << size << " bytes"
            << " | Network delay: "
            << m_stats[name].delayMs << " ms\n";
    }

    void ProcessMessage(
        const std::string& operation,
        const std::string& expectedMessage,
        const std::string& nextMessage,
        Ptr<Socket> nextSocket,
        const std::string& receivedName,
        Ptr<Socket> receiveSocket)
    {
        if (m_failed || m_authenticated)
            return;

        try
        {
            auto received = ReceivePayload(receiveSocket);

            RecordReception(receivedName, received.size());

            std::cout
                << "[PYTHON] Invoking "
                << operation << " after UDP reception.\n";

            auto start = std::chrono::steady_clock::now();

            std::string response = m_worker.Request(
                operation,
                &received
            );

            auto end = std::chrono::steady_clock::now();

            double processingMs =
                std::chrono::duration<double, std::milli>(
                    end - start
                ).count();

            std::cout
                << "[PYTHON] " << operation
                << " completed in " << processingMs
                << " ms\n";

            CheckWorkerResponse(response);

            std::string generated =
                UmapeWorkerClient::GetJsonString(
                    response, "message"
                );

            if (generated != expectedMessage)
            {
                throw std::runtime_error(
                    "Unexpected message generated by Python"
                );
            }

            auto nextPayload =
                UmapeWorkerClient::Base64Decode(
                    UmapeWorkerClient::GetJsonString(
                        response, "payload"
                    )
                );

            SendMessage(
                nextMessage,
                nextSocket,
                nextPayload
            );
        }
        catch (const std::exception& e)
        {
            Fail(e.what());
        }
    }

    void ReceiveM1(Ptr<Socket> socket)
    {
        ProcessMessage(
            "RECEIVE_M1", "M2", "M2",
            m_uavTxRSU, "M1", socket
        );
    }

    void ReceiveM2(Ptr<Socket> socket)
    {
        ProcessMessage(
            "RECEIVE_M2", "M3", "M3",
            m_rsuTx, "M2", socket
        );
    }

    void ReceiveM3(Ptr<Socket> socket)
    {
        ProcessMessage(
            "RECEIVE_M3", "M4", "M4",
            m_uavTxVehicle, "M3", socket
        );
    }

    void ReceiveM4(Ptr<Socket> socket)
    {
        if (m_failed || m_authenticated)
            return;

        try
        {
            auto received = ReceivePayload(socket);

            RecordReception("M4", received.size());

            std::cout
                << "[PYTHON] Invoking RECEIVE_M4 after UDP reception.\n";

            auto start = std::chrono::steady_clock::now();

            std::string response = m_worker.Request(
                "RECEIVE_M4",
                &received
            );

            auto end = std::chrono::steady_clock::now();

            double processingMs =
                std::chrono::duration<double, std::milli>(
                    end - start
                ).count();

            std::cout
                << "[PYTHON] RECEIVE_M4 completed in "
                << processingMs << " ms\n";

            CheckWorkerResponse(response);

            if (response.find("\"authentication\": \"SUCCESS\"")
                    == std::string::npos
                && response.find("\"authentication\":\"SUCCESS\"")
                    == std::string::npos)
            {
                throw std::runtime_error(
                    "Final authentication unsuccessful"
                );
            }

            if (response.find("\"session_key_match\": true")
                    == std::string::npos
                && response.find("\"session_key_match\":true")
                    == std::string::npos)
            {
                throw std::runtime_error(
                    "Session key agreement not confirmed"
                );
            }

            m_authenticated = true;

            std::cout
                << "\n====================================\n"
                << "AUTHENTICATION SUCCESS\n"
                << "SESSION KEY AGREEMENT VERIFIED\n"
                << "====================================\n";
        }
        catch (const std::exception& e)
        {
            Fail(e.what());
        }
    }

    void Fail(const std::string& reason)
    {
        if (m_failed || m_authenticated)
            return;

        m_failed = true;

        std::cerr
            << "\n[AUTHENTICATION FAILED] "
            << reason << "\n";

        std::cerr
            << "[COORDINATOR] No further messages will be generated.\n";
    }

public:

    void PrintResults(const std::string& resultFile)
    {
        std::ofstream csv(resultFile);

        csv << "Message,Sender,Receiver,SizeBytes,"
            << "Sent,Received,NetworkDelayMs\n";

        uint32_t tx = 0;
        uint32_t rx = 0;
        double totalDelay = 0.0;

        std::cout
            << "\n========== NETWORK-COUPLED RESULTS ==========\n";

        for (auto& item : m_stats)
        {
            const std::string& name = item.first;
            StageStats& s = item.second;

            tx += s.sent ? 1 : 0;
            rx += s.received ? 1 : 0;

            if (s.received)
                totalDelay += s.delayMs;

            std::cout
                << name
                << " | Bytes: " << s.size
                << " | Sent: " << s.sent
                << " | Received: " << s.received
                << " | Delay: " << s.delayMs << " ms\n";

            csv << name << ","
                << s.sender << ","
                << s.receiver << ","
                << s.size << ","
                << s.sent << ","
                << s.received << ","
                << s.delayMs << "\n";
        }

        double pdr = tx
            ? static_cast<double>(rx) / tx * 100.0
            : 0.0;

        double avgDelay = rx
            ? totalDelay / rx
            : 0.0;

        double duration = 0.0;

        if (rx > 0)
        {
            duration =
                (m_lastReceive - m_firstSend).GetSeconds();
        }

        double throughput = duration > 0
            ? (m_totalBytes * 8.0) / duration / 1000000.0
            : 0.0;

        std::cout
            << "\nMessages transmitted: " << tx
            << "\nMessages received: " << rx
            << "\nPDR: " << pdr << "%"
            << "\nAverage network delay: " << avgDelay << " ms"
            << "\nAuthentication success: "
            << (m_authenticated ? "YES" : "NO")
            << "\nSession key agreement: "
            << (m_authenticated ? "YES" : "NO")
            << "\nApplication payload throughput: "
            << throughput << " Mbps\n";

        csv.close();

        std::cout << "\nCSV saved: " << resultFile << "\n";
    }
};

// ----------------------------------------------------
// MAIN
// ----------------------------------------------------

int main(int argc, char* argv[])
{
    double simulationTime = 30.0;
    double distance = 50.0;

    std::string resultFile =
        "/home/joynur-rahman/umape_implementation/"
        "ns3_integration/results/umape_ns3_network_coupled.csv";

    CommandLine cmd(__FILE__);

    cmd.AddValue("simulationTime", "Simulation duration", simulationTime);
    cmd.AddValue("distance", "Distance between nodes", distance);
    cmd.AddValue("resultFile", "CSV output path", resultFile);

    cmd.Parse(argc, argv);

    NodeContainer nodes;
    nodes.Create(3);

    Ptr<Node> vehicle = nodes.Get(0);
    Ptr<Node> uav = nodes.Get(1);
    Ptr<Node> rsu = nodes.Get(2);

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

    OlsrHelper olsr;

    Ipv4ListRoutingHelper list;
    list.Add(olsr, 10);

    InternetStackHelper internet;
    internet.SetRoutingHelper(list);
    internet.Install(nodes);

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

    std::cout
        << "\nVehicle: " << vehicleAddress
        << "\nUAV: " << uavAddress
        << "\nRSU: " << rsuAddress << "\n";

    Ptr<UMAPECoordinator> coordinator =
        CreateObject<UMAPECoordinator>();

    coordinator->Setup(
        vehicle,
        uav,
        rsu,
        vehicleAddress,
        uavAddress,
        rsuAddress
    );

    vehicle->AddApplication(coordinator);

    coordinator->SetStartTime(Seconds(1.0));
    coordinator->SetStopTime(Seconds(simulationTime - 1.0));

    std::cout
        << "\nStarting network-coupled UMAPE simulation...\n";

    Simulator::Stop(Seconds(simulationTime));
    Simulator::Run();

    coordinator->PrintResults(resultFile);

    Simulator::Destroy();

    return 0;
}
