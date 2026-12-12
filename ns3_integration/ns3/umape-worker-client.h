#ifndef UMAPE_WORKER_CLIENT_H
#define UMAPE_WORKER_CLIENT_H

#include <string>
#include <vector>
#include <stdexcept>
#include <sstream>
#include <cstdint>
#include <cmath>
#include <cctype>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <cstdlib>
class UmapeWorkerClient
{
public:
    UmapeWorkerClient()
        : m_socket(-1)
    {
    }

    ~UmapeWorkerClient()
    {
        Close();
    }

    bool Connect(
        const std::string& host = "127.0.0.1",
        uint16_t port = 8765)
    {
        m_socket = socket(AF_INET, SOCK_STREAM, 0);

        if (m_socket < 0)
            return false;

        timeval timeout{};
        timeout.tv_sec = 10;
        timeout.tv_usec = 0;

        setsockopt(
            m_socket,
            SOL_SOCKET,
            SO_RCVTIMEO,
            &timeout,
            sizeof(timeout)
        );

        sockaddr_in address{};
        address.sin_family = AF_INET;
        address.sin_port = htons(port);

        if (inet_pton(
                AF_INET,
                host.c_str(),
                &address.sin_addr) <= 0)
        {
            Close();
            return false;
        }

        if (connect(
                m_socket,
                reinterpret_cast<sockaddr*>(&address),
                sizeof(address)) < 0)
        {
            Close();
            return false;
        }

        return true;
    }

    void Close()
    {
        if (m_socket >= 0)
        {
            close(m_socket);
            m_socket = -1;
        }
    }

    static std::string Base64Encode(
        const std::vector<uint8_t>& data)
    {
        static const char table[] =
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "abcdefghijklmnopqrstuvwxyz"
            "0123456789+/";

        std::string output;
        int val = 0;
        int bits = -6;

        for (uint8_t c : data)
        {
            val = (val << 8) + c;
            bits += 8;

            while (bits >= 0)
            {
                output.push_back(
                    table[(val >> bits) & 0x3F]
                );

                bits -= 6;
            }
        }

        if (bits > -6)
        {
            output.push_back(
                table[((val << 8) >> (bits + 8)) & 0x3F]
            );
        }

        while (output.size() % 4)
            output.push_back('=');

        return output;
    }

    static std::vector<uint8_t> Base64Decode(
        const std::string& input)
    {
        static const std::string table =
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "abcdefghijklmnopqrstuvwxyz"
            "0123456789+/";

        std::vector<uint8_t> output;

        int val = 0;
        int bits = -8;

        for (unsigned char c : input)
        {
            if (c == '=')
                break;

            size_t index = table.find(c);

            if (index == std::string::npos)
                throw std::runtime_error("Invalid Base64");

            val = (val << 6) + static_cast<int>(index);
            bits += 6;

            if (bits >= 0)
            {
                output.push_back(
                    static_cast<uint8_t>(
                        (val >> bits) & 0xFF
                    )
                );

                bits -= 8;
            }
        }

        return output;
    }

    std::string Request(
        const std::string& operation,
        const std::vector<uint8_t>* payload = nullptr)
    {
        if (m_socket < 0)
            throw std::runtime_error("Worker TCP not connected");

        std::ostringstream request;

        request << "{\"operation\":\""
                << operation << "\"";

        if (payload != nullptr)
        {
            request << ",\"payload\":\""
                    << Base64Encode(*payload)
                    << "\"";
        }

        request << "}\n";

        std::string outgoing = request.str();

        size_t sent = 0;

        while (sent < outgoing.size())
        {
            ssize_t n = send(
                m_socket,
                outgoing.data() + sent,
                outgoing.size() - sent,
                0
            );

            if (n <= 0)
                throw std::runtime_error("TCP send failed");

            sent += static_cast<size_t>(n);
        }

        std::string response;

        char c;

        while (true)
        {
            ssize_t n = recv(m_socket, &c, 1, 0);

            if (n <= 0)
                throw std::runtime_error(
                    "TCP response failed or timed out"
                );

            if (c == '\n')
                break;

            response.push_back(c);
        }

        return response;
    }

    static std::string GetJsonString(
        const std::string& json,
        const std::string& key)
    {
        std::string search = "\"" + key + "\"";

        size_t pos = json.find(search);

        if (pos == std::string::npos)
            throw std::runtime_error(
                "Missing JSON field: " + key
            );

        pos = json.find(':', pos);

        if (pos == std::string::npos)
            throw std::runtime_error("Invalid JSON");

        pos = json.find('"', pos);

        if (pos == std::string::npos)
            throw std::runtime_error("Invalid JSON string");

        size_t end = json.find('"', pos + 1);

        if (end == std::string::npos)
            throw std::runtime_error("Invalid JSON string");

        return json.substr(pos + 1, end - pos - 1);
    }
    static double GetJsonNumber(
        const std::string& json,
        const std::string& key)
    {
        std::string search = "\"" + key + "\"";

        size_t pos = json.find(search);

        if (pos == std::string::npos)
            throw std::runtime_error(
                "Missing JSON numeric field: " + key
            );

        pos = json.find(':', pos);

        if (pos == std::string::npos)
            throw std::runtime_error("Invalid JSON");

        ++pos;

        while (pos < json.size() &&
               std::isspace(
                   static_cast<unsigned char>(json[pos])))
        {
            ++pos;
        }

        char* end = nullptr;

        double value = std::strtod(
            json.c_str() + pos,
            &end
        );

        if (end == json.c_str() + pos)
            throw std::runtime_error(
                "Invalid JSON number: " + key
            );

        if (!std::isfinite(value) || value < 0.0)
            throw std::runtime_error(
                "Invalid processing time: " + key
            );

        return value;
    }
    static bool IsOk(const std::string& json)
    {
        return json.find("\"ok\": true") != std::string::npos
            || json.find("\"ok\":true") != std::string::npos;
    }

private:
    int m_socket;
};

#endif
