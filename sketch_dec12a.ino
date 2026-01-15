#include <DHT.h>
#include <Stepper.h>

// Pin definitions
const int ledA4 = A4;          // LED A4 pin
const int ledA5 = A5;          // LED A5 pin
const int ledA6 = A6;          // Reserved LED A6
const int ledA0 = A0;          // LED A0 pin
const int buttonPin = 8;       // Button pin
const int pirPin = 13;         // PIR sensor pin
const int dhtPin = 12;         // DHT sensor signal pin
const int motorPins[] = {7, 6, 5, 4};  // Stepper motor pins

// DHT sensor definition
#define DHTTYPE DHT11
DHT dht(dhtPin, DHTTYPE);

// Stepper motor definition
const int stepsPerRevolution = 2048;  // Steps per revolution for the stepper motor
Stepper myStepper(stepsPerRevolution, motorPins[0], motorPins[1], motorPins[2], motorPins[3]);

// Global variables
bool programStarted = false;  // Program start flag

void setup() {
  // Initialize serial communication
  Serial.begin(9600);
  Serial.println("\nProgram initialized. Waiting for button press to start...\n");

  // Initialize pin modes
  pinMode(ledA4, OUTPUT);
  pinMode(ledA5, OUTPUT);
  pinMode(ledA6, OUTPUT);
  pinMode(ledA0, OUTPUT);
  pinMode(buttonPin, INPUT_PULLUP);
  pinMode(pirPin, INPUT);

  // Initialize DHT sensor
  dht.begin();

  // Initialize stepper motor speed
  myStepper.setSpeed(10);  // Set speed to 10 RPM
}

void loop() {
  // Wait for button press to start the program
  if (!programStarted && digitalRead(buttonPin) == LOW) {
    programStarted = true;
    delay(5000);
    Serial.println("Program started!");
    digitalWrite(ledA4, HIGH);  // Turn on LED A4
  }

  // Skip subsequent logic if the program has not started
  if (!programStarted) return;

  // Detect PIR sensor signal
  int pirState = digitalRead(pirPin);
  if (pirState == HIGH) {
    Serial.println("recording");
    digitalWrite(ledA0, HIGH);  // Turn on LED A0
    delay(5000);
  } else {
    digitalWrite(ledA0, LOW);   // Turn off LED A0
  }

  // Detect serial input
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();  // Remove leading and trailing spaces

    // Handle "close" command
    if (command == "close") {
      Serial.println("Stepper motor rotating 90 degrees clockwise. LED A5 on.");
      myStepper.step(stepsPerRevolution / 4);  // Rotate 90 degrees clockwise
      digitalWrite(ledA5, HIGH);              // Turn on LED A5
    }

    // Handle "open" command
    else if (command == "open") {
      Serial.println("Stepper motor rotating 90 degrees counterclockwise. LED A5 off.");
      myStepper.step(-stepsPerRevolution / 4);  // Rotate 90 degrees counterclockwise
      digitalWrite(ledA5, LOW);                 // Turn off LED A5
    }

    // Handle "temp" command
    else if (command == "temp") {
      float humidity = dht.readHumidity();
      float temperature = dht.readTemperature();
      if (isnan(humidity) || isnan(temperature)) {
        Serial.println("Failed to read from DHT sensor!");
      } else {
        Serial.print("Humidity: ");
        Serial.print(humidity);
        Serial.print("%  Temperature: ");
        Serial.print(temperature);
        Serial.println("C");
      }
    }
  }
}
