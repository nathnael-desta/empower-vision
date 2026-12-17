#include <WiFi.h>
#include <WebSocketsServer.h>
#include "secrets.h"

WebSocketsServer webSocket = WebSocketsServer(80);

void onWebSocketEvent(uint8_t num,
                      WStype_t type,
                      uint8_t *payload,
                      size_t length) {
  switch (type) {
    case WStype_DISCONNECTED:
      Serial.printf("[%u] Disconnected!\n", num);
      break;
    case WStype_CONNECTED: {
      IPAddress ip = webSocket.remoteIP(num);
      Serial.printf("[%u] Connection from %s\n", num, ip.toString().c_str());
      break;
    }
    case WStype_TEXT:
      Serial.printf("[%u] Text: %s\n", num, payload);
      webSocket.broadcastTXT("send sms and call");
      break;
    default:
      break;
  }
}

// Pin mapping note:
// - Bench breadboard prototype (default below): tiltPin = 27, immediate indicator = 12, delayed indicator = 14, SOS button = 13
// - Cane-mounted Smart Walking Stick schematic (hardware/schematics/smart_walking_stick.ckt):
//   tiltPin = 21 (SW-520D, INPUT_PULLUP), Piezo Buzzer = 12, Status LED + 220R = 14, SOS Push Button (10k pull-down) = 13
const int tiltPin = 27;
const int immediateLEDPin = 12;
const int delayedLEDPin = 14;
const int emergencyPushButtonPin = 13;

bool isTilted = false;
bool emergencyTiltSignalOn = false;
bool emergencyButtonSignalOn = false;
unsigned long tiltStartTime = 0;
const unsigned long delayTime = 15UL * 1000UL;
const unsigned long soundDelay = 3UL * 1000UL;

void setup() {
  Serial.begin(115200);
  Serial.println("Connecting");
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected!");
  Serial.print("My IP address: ");
  Serial.println(WiFi.localIP());

  webSocket.begin();
  webSocket.onEvent(onWebSocketEvent);

  pinMode(tiltPin, INPUT_PULLUP);
  pinMode(immediateLEDPin, OUTPUT);
  pinMode(delayedLEDPin, OUTPUT);
  pinMode(emergencyPushButtonPin, INPUT);
}

void loop() {
  webSocket.loop();

  int tiltState = digitalRead(tiltPin);
  int emergencyButtonState = digitalRead(emergencyPushButtonPin);

  if (tiltState == HIGH) {
    if (!isTilted) {
      isTilted = true;
      tiltStartTime = millis();
    } else {
      if (millis() - tiltStartTime >= soundDelay) {
        digitalWrite(immediateLEDPin, HIGH);
      }

      if (millis() - tiltStartTime >= delayTime) {
        digitalWrite(delayedLEDPin, HIGH);
        if (!emergencyTiltSignalOn) {
          const char *msg = "send sms and call";
          webSocket.broadcastTXT(msg, strlen(msg));
          emergencyTiltSignalOn = true;
        }
      }
    }
  } else {
    if (isTilted) {
      isTilted = false;
      tiltStartTime = millis();
      digitalWrite(immediateLEDPin, LOW);
      digitalWrite(delayedLEDPin, LOW);
      emergencyTiltSignalOn = false;
    }
  }

  if (emergencyButtonState) {
    if (!emergencyButtonSignalOn) {
      Serial.println("Sending emergency trigger");
      const char *msg = "send sms and call";
      webSocket.broadcastTXT(msg, strlen(msg));
      emergencyButtonSignalOn = true;
    }
  } else {
    emergencyButtonSignalOn = false;
  }

  delay(100);
}
