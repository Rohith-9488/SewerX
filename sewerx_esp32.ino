/*
  SewerX ESP32 — Motor side
  Receives serial commands from the laptop ROS 2 bridge:
    M <left_pwm> <right_pwm>
  Example: M 150 150 = forward, M -150 150 = turn, M 0 0 = stop

  Wiring (L298N):
    ENA  -> GPIO 25  (left speed, PWM)
    IN1  -> GPIO 26  (left dir)
    IN2  -> GPIO 27  (left dir)
    IN3  -> GPIO 32  (right dir)
    IN4  -> GPIO 14  (right dir)
    ENB  -> GPIO 33  (right speed, PWM)
    GND  -> GND (common ground with L298N + battery -)
    Battery 6-12V -> L298N 12V input. Power ESP32 from laptop USB.

  Test with Serial Monitor at 115200:
    Type: M 150 150   -> forward
    Type: M 0 0       -> stop
*/

#define ENA 25
#define IN1 26
#define IN2 27
#define IN3 32
#define IN4 14
#define ENB 33

unsigned long lastCmdTime = 0;

void setup() {
  Serial.begin(115200);

  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(ENB, OUTPUT);

  stopMotors();
  lastCmdTime = millis();
  Serial.println("SewerX ready. Send: M <left> <right>");
}

void loop() {
  // Safety: if no command for 1 second, stop
  if (millis() - lastCmdTime > 1000) {
    stopMotors();
  }

  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() == 0) return;

    // Parse "M 150 150"
    if (line.charAt(0) == 'M') {
      int firstSpace = line.indexOf(' ');
      int secondSpace = line.indexOf(' ', firstSpace + 1);
      if (firstSpace > 0 && secondSpace > 0) {
        int left = line.substring(firstSpace + 1, secondSpace).toInt();
        int right = line.substring(secondSpace + 1).toInt();
        drive(left, right);
        lastCmdTime = millis();
      }
    }
  }
}

void drive(int left, int right) {
  driveMotor(left, ENA, IN1, IN2);
  driveMotor(right, ENB, IN3, IN4);
}

void driveMotor(int pwm, int enPin, int in1, int in2) {
  pwm = constrain(pwm, -255, 255);
  if (pwm >= 0) {
    digitalWrite(in1, HIGH);
    digitalWrite(in2, LOW);
    analogWrite(enPin, pwm);
  } else {
    digitalWrite(in1, LOW);
    digitalWrite(in2, HIGH);
    analogWrite(enPin, -pwm);
  }
}

void stopMotors() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);
}
