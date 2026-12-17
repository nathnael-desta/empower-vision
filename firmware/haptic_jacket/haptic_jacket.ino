// Empower Vision — Wearable Haptic Jacket (Arduino Nano)
// Left/Right HC-SR04 ultrasonic ranging -> PWM low-side vibration motor feedback
// Driver stage per channel: Arduino PWM pin -> 1 kOhm resistor -> 2N2222 NPN base
// (Emitter -> GND, Collector -> Motor (-), Motor (+) -> 5V/3.3V rail, 1N4007 flyback across motor)

#define TRIG_LEFT 3
#define ECHO_LEFT 4
#define TRIG_RIGHT 9
#define ECHO_RIGHT 10
#define MOTOR_LEFT 5
#define MOTOR_RIGHT 11

void setup() {
  Serial.begin(9600);
  pinMode(MOTOR_LEFT, OUTPUT);
  pinMode(MOTOR_RIGHT, OUTPUT);
  pinMode(TRIG_LEFT, OUTPUT);
  pinMode(TRIG_RIGHT, OUTPUT);
  pinMode(ECHO_LEFT, INPUT);
  pinMode(ECHO_RIGHT, INPUT);
}

void loop() {
  // Trigger Left HC-SR04
  digitalWrite(TRIG_LEFT, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_LEFT, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_LEFT, LOW);
  long durationLeft = pulseIn(ECHO_LEFT, HIGH);

  // Trigger Right HC-SR04
  digitalWrite(TRIG_RIGHT, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_RIGHT, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_RIGHT, LOW);
  long durationRight = pulseIn(ECHO_RIGHT, HIGH);

  int motorLeftSpeed = 0;
  int motorRightSpeed = 0;
  int distanceLeft = durationLeft * 0.034 / 2;
  int distanceRight = durationRight * 0.034 / 2;

  if (distanceLeft > 0 && distanceLeft <= 30) {
    motorLeftSpeed = map(distanceLeft, 1, 50, 255, 0);
    motorLeftSpeed = constrain(motorLeftSpeed, 0, 255);
  }
  if (distanceRight > 0 && distanceRight <= 30) {
    motorRightSpeed = map(distanceRight, 1, 50, 255, 0);
    motorRightSpeed = constrain(motorRightSpeed, 0, 255);
  }

  analogWrite(MOTOR_LEFT, motorLeftSpeed);
  analogWrite(MOTOR_RIGHT, motorRightSpeed);

  Serial.print("Distance left: ");
  Serial.print(distanceLeft);
  Serial.print(" cm | PWM Left: ");
  Serial.print(motorLeftSpeed);
  Serial.print(" | Distance Right: ");
  Serial.print(distanceRight);
  Serial.print(" cm | PWM Right: ");
  Serial.println(motorRightSpeed);

  delay(100);
}
