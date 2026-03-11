import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List, Dict
from twilio.rest import Client
import logging

logger = logging.getLogger(__name__)

# Twilio Configuration
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")
DEFAULT_PHONE_COUNTRY_CODE = os.getenv("DEFAULT_PHONE_COUNTRY_CODE", "1").lstrip("+").strip()

# Email Configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")


class NotificationService:
    """Service to send SMS and Email notifications for alerts"""

    _SENSOR_GUIDANCE: Dict[str, Dict[str, Dict[str, List[str]]]] = {
        "temperature": {
            "high": {
                "precautions": [
                    "Increase monitoring frequency (temperature + dissolved oxygen).",
                    "Reduce/stop feeding until conditions stabilize.",
                    "Watch for fish gasping, lethargy, or abnormal behavior.",
                ],
                "overcome": [
                    "Increase aeration (paddle wheel/air stones) to prevent oxygen crash.",
                    "Provide shade (shade net/plant cover) and reduce direct sunlight exposure.",
                    "Do partial water exchange with cooler water (avoid sudden temperature shock).",
                ],
            },
            "low": {
                "precautions": [
                    "Avoid sudden water exchange that can further drop temperature.",
                    "Monitor fish activity and feeding response closely.",
                ],
                "overcome": [
                    "Use pond covers/windbreaks to reduce heat loss.",
                    "If available, use heaters or warm-water mixing gradually.",
                    "Feed lightly (only if fish are actively feeding).",
                ],
            },
        },
        "ph": {
            "high": {
                "precautions": [
                    "Stop adding lime/alkaline products.",
                    "Measure alkalinity and ammonia (toxicity increases at higher pH).",
                ],
                "overcome": [
                    "Do partial water exchange to dilute alkalinity.",
                    "Increase aeration to stabilize pH swings (especially if algae bloom).",
                    "If trained, use pH reducers/buffers slowly and in small doses.",
                ],
            },
            "low": {
                "precautions": [
                    "Avoid overfeeding; reduce organic load.",
                    "Check for acid runoff/rainwater dilution and confirm sensor calibration.",
                ],
                "overcome": [
                    "Apply agricultural lime/dolomite gradually (do not spike pH).",
                    "Increase aeration to improve CO₂ stripping.",
                    "Partial water exchange if water is heavily acidic/contaminated.",
                ],
            },
        },
        "dissolved_oxygen": {
            "low": {
                "precautions": [
                    "Treat as urgent: low DO can cause rapid mortality.",
                    "Stop feeding immediately.",
                    "Remove dead fish and reduce organic waste.",
                ],
                "overcome": [
                    "Turn on maximum aeration immediately (paddle wheel/blower).",
                    "Do partial water exchange if aeration alone is not enough.",
                    "Reduce stocking density / increase aeration capacity long-term.",
                ],
            },
            "high": {
                "precautions": [
                    "Verify sensor calibration (very high DO readings can be probe error).",
                    "Observe for signs of gas bubble disease in extreme cases.",
                ],
                "overcome": [
                    "Reduce excessive aeration if DO is truly supersaturated.",
                    "Create gentle surface agitation and allow levels to normalize.",
                ],
            },
        },
        "turbidity": {
            "high": {
                "precautions": [
                    "Avoid disturbing pond bottom (netting/rapid water movement).",
                    "Monitor gills/respiration; turbidity can stress fish and reduce feeding.",
                ],
                "overcome": [
                    "Use settling/filtration where possible; allow suspended solids to settle.",
                    "Reduce feeding and remove excess organic waste.",
                    "Partial water exchange and improve inlet filtration.",
                ],
            }
        },
        "water_level": {
            "high": {
                "precautions": [
                    "Inspect bunds/embankments and overflow paths for erosion/leaks.",
                    "Prevent escapes and protect electrical aeration equipment.",
                ],
                "overcome": [
                    "Drain excess water gradually using spillways/outlets.",
                    "Improve drainage and clear blockages in outlets.",
                ],
            },
            "low": {
                "precautions": [
                    "Monitor temperature and dissolved oxygen (shallow water heats faster).",
                    "Watch fish concentration at low spots/inlets.",
                ],
                "overcome": [
                    "Add water gradually and check for leaks or pump issues.",
                    "Reduce evaporation impact with shade/windbreaks when feasible.",
                ],
            },
        },
        "ammonia": {
            "high": {
                "precautions": [
                    "Stop/reduce feeding immediately.",
                    "Check pH (ammonia toxicity increases as pH rises).",
                    "Increase monitoring for fish stress at surface.",
                ],
                "overcome": [
                    "Increase aeration to support nitrifying bacteria and reduce stress.",
                    "Partial water exchange to dilute ammonia.",
                    "Improve biofiltration; consider zeolite/probiotics where appropriate.",
                ],
            }
        },
        "salinity": {
            "high": {
                "precautions": [
                    "Check for evaporation concentration or salt dosing mistakes.",
                    "Avoid sudden dilution that can shock fish.",
                ],
                "overcome": [
                    "Add freshwater gradually / partial water exchange to reduce salinity.",
                    "Fix leaks or cover to reduce evaporation where feasible.",
                ],
            },
            "low": {
                "precautions": [
                    "Confirm if low salinity is expected for the species.",
                    "Avoid rapid salinity changes.",
                ],
                "overcome": [
                    "Add salt/brackish water gradually to reach target range.",
                    "Reduce freshwater inflow dilution (rain/runoff management).",
                ],
            },
        },
        "nitrate": {
            "high": {
                "precautions": [
                    "Reduce feeding and check overall filtration performance.",
                    "Monitor for long-term stress signs (slow growth, poor appetite).",
                ],
                "overcome": [
                    "Partial water changes to bring nitrate down.",
                    "Improve biofiltration / add plants or denitrification media if applicable.",
                    "Reduce stocking density and organic loading long-term.",
                ],
            }
        },
        "orp": {
            "low": {
                "precautions": [
                    "Low ORP often indicates high organic load; watch for disease risk.",
                    "Check if aeration and filtration are running properly.",
                ],
                "overcome": [
                    "Increase aeration and remove organic waste (sludge/uneaten feed).",
                    "Clean filters and do partial water exchange.",
                ],
            },
            "high": {
                "precautions": [
                    "Very high ORP can indicate oxidizer overdose (ozone/chlorine).",
                    "Observe fish for irritation and unusual behavior.",
                ],
                "overcome": [
                    "Stop any oxidizer dosing immediately and do partial water exchange.",
                    "Use activated carbon / dechlorination methods if relevant.",
                ],
            },
        },
    }

    @staticmethod
    def _normalize_sensor_key(sensor_name: str) -> str:
        return (sensor_name or "").strip().lower().replace(" ", "_")

    @staticmethod
    def _humanize_sensor(sensor_key: str) -> str:
        return (sensor_key or "").replace("_", " ").strip().title() or "Sensor"

    @staticmethod
    def _direction(current_value: float, threshold_value: float) -> str:
        return "high" if current_value > threshold_value else "low"

    @staticmethod
    def _build_guidance_html(sensor_name: str, current_value: float, threshold_value: float) -> str:
        sensor_key = NotificationService._normalize_sensor_key(sensor_name)
        direction = NotificationService._direction(current_value, threshold_value)

        guidance = NotificationService._SENSOR_GUIDANCE.get(sensor_key, {}).get(direction)
        if not guidance:
            return f"""
            <div style="background-color: #eef5ff; padding: 15px; border-radius: 5px; margin-bottom: 20px; border-left: 4px solid #007bff;">
                <h3 style="margin-top: 0;">Precautions & How to Fix</h3>
                <p style="margin: 0;">
                    Please verify the {NotificationService._humanize_sensor(sensor_key)} reading and take corrective action as per your SOP.
                </p>
            </div>
            """

        precautions = "".join(f"<li>{item}</li>" for item in guidance.get("precautions", []))
        overcome_title = "How to bring it down" if direction == "high" else "How to raise it"
        overcome = "".join(f"<li>{item}</li>" for item in guidance.get("overcome", []))
        status_label = "HIGH" if direction == "high" else "LOW"
        compare_label = "&gt;" if direction == "high" else "&lt;"

        return f"""
        <div style="background-color: #eef5ff; padding: 15px; border-radius: 5px; margin-bottom: 20px; border-left: 4px solid #007bff;">
            <h3 style="margin-top: 0;">Precautions & How to Fix</h3>
            <p style="margin-top: 0;">
                <strong>Status:</strong> {NotificationService._humanize_sensor(sensor_key)} is <strong>{status_label}</strong>
                ({current_value} {compare_label} {threshold_value})
            </p>
            <table style="width: 100%; border-collapse: collapse;">
                <tr>
                    <td style="vertical-align: top; width: 50%; padding-right: 10px;">
                        <strong>Precautions to take</strong>
                        <ul style="margin: 8px 0 0 18px;">{precautions}</ul>
                    </td>
                    <td style="vertical-align: top; width: 50%; padding-left: 10px;">
                        <strong>{overcome_title}</strong>
                        <ul style="margin: 8px 0 0 18px;">{overcome}</ul>
                    </td>
                </tr>
            </table>
        </div>
        """

    @staticmethod
    def format_phone_number(phone: str) -> str:
        """
        Format phone number to E.164 format (+1234567890)
        
        Args:
            phone (str): Phone number in any format (e.g., 9014908994, 901-490-8994, +1 901 490 8994)
            
        Returns:
            str: Formatted phone in E.164 format (+1234567890) or original if already formatted
        """
        if not phone:
            return ""

        raw = phone.strip()

        # If already E.164-ish, normalize to "+" + digits.
        if raw.startswith("+"):
            digits = "".join(c for c in raw if c.isdigit())
            if 10 <= len(digits) <= 15:
                return f"+{digits}"
            return ""

        digits = "".join(c for c in raw if c.isdigit())

        # Common local formats (e.g. India leading 0).
        if len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]

        # If it's a local 10-digit number, prefix configured country code (default: 1).
        if len(digits) == 10:
            if not DEFAULT_PHONE_COUNTRY_CODE:
                return ""
            return f"+{DEFAULT_PHONE_COUNTRY_CODE}{digits}"

        # If it already includes country code but no '+', assume it's usable as-is.
        if 10 < len(digits) <= 15:
            return f"+{digits}"

        return ""

    @staticmethod
    def send_sms(phone_number: str, message: str) -> bool:
        """
        Send SMS alert to user's phone number via Twilio
        
        Args:
            phone_number (str): User's phone number (any format, will be auto-formatted)
            message (str): SMS message content
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            # Validate credentials
            if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN or not TWILIO_PHONE_NUMBER:
                logger.warning("❌ SMS FAILED: Twilio credentials not configured - SMS will not be sent")
                logger.debug(f"   Account SID: {bool(TWILIO_ACCOUNT_SID)}, Auth Token: {bool(TWILIO_AUTH_TOKEN)}, Phone: {bool(TWILIO_PHONE_NUMBER)}")
                return False

            # Validate phone number
            if not phone_number:
                logger.warning("❌ SMS FAILED: No phone number provided - cannot send SMS without recipient")
                return False

            # Format phone number to E.164
            formatted_phone = NotificationService.format_phone_number(phone_number)
            
            if not formatted_phone or not formatted_phone.startswith('+'):
                logger.warning(f"❌ SMS FAILED: Could not format phone number '{phone_number}' to valid format")
                return False

            logger.info(f"📤 [SMS] Attempting to send SMS to {formatted_phone} (original: {phone_number})")
            client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            
            # Check account type to warn about trial restrictions
            try:
                account = client.api.account.fetch()
                if account.type == "Trial":
                    logger.warning(f"⚠️  [SMS TRIAL ACCOUNT] Twilio trial account detected - SMS only works with VERIFIED phone numbers!")
                    logger.warning(f"⚠️  [SMS TRIAL ACCOUNT] To receive SMS, go to https://www.twilio.com/console -> Verified Caller IDs and add your number")
            except:
                pass  # Don't fail if we can't fetch account info
            
            sms = client.messages.create(
                body=message,
                from_=TWILIO_PHONE_NUMBER,
                to=formatted_phone
            )
            
            # Check message status
            logger.info(f"📤 [SMS SENT] Message SID: {sms.sid} | Status: {sms.status} | To: {formatted_phone}")
            
            # Log warnings for error statuses that might appear on retry
            if sms.error_code:
                logger.warning(f"⚠️  [SMS] Error code {sms.error_code}: {sms.error_message}")
                return False
            
            return True

        except Exception as exc:
            logger.error(f"❌ [SMS ERROR] Failed to send SMS to {phone_number}: {str(exc)}")
            return False

    @staticmethod
    def send_email(recipient_email: str, subject: str, body: str, is_html: bool = True) -> bool:
        """
        Send email alert to admin
        
        Args:
            recipient_email (str): Recipient's email address
            subject (str): Email subject
            body (str): Email body
            is_html (bool): Whether body is HTML formatted
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            # Validate credentials
            if not SENDER_EMAIL or not SENDER_PASSWORD:
                logger.warning("❌ EMAIL FAILED: Email credentials not configured - emails will not be sent")
                logger.debug(f"   Sender Email: {bool(SENDER_EMAIL)}, Password: {bool(SENDER_PASSWORD)}")
                return False

            # Validate recipient email
            if not recipient_email:
                logger.warning("❌ EMAIL FAILED: No recipient email provided - cannot send email without recipient")
                return False

            # Validate email format
            if '@' not in recipient_email:
                logger.warning(f"❌ EMAIL FAILED: Invalid email format '{recipient_email}'")
                return False

            logger.info(f"📤 [EMAIL] Attempting to send email to {recipient_email}")
            logger.debug(f"📧 [EMAIL] Subject: {subject}")
            
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = SENDER_EMAIL
            message["To"] = recipient_email

            # Attach body
            mime_type = "html" if is_html else "plain"
            message.attach(MIMEText(body, mime_type))

            # Send email
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
                server.starttls()
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.send_message(message)

            logger.info(f"✅ [EMAIL SUCCESS] Email sent successfully to {recipient_email}")
            return True

        except smtplib.SMTPAuthenticationError as exc:
            logger.error(f"❌ [EMAIL AUTH ERROR] SMTP authentication failed - check SENDER_EMAIL and SENDER_PASSWORD: {str(exc)}")
            return False
        except smtplib.SMTPException as exc:
            logger.error(f"❌ [EMAIL SMTP ERROR] SMTP error sending to {recipient_email}: {str(exc)}")
            return False
        except Exception as exc:
            logger.error(f"❌ [EMAIL ERROR] Failed to send email to {recipient_email}: {str(exc)}")
            return False

    @staticmethod
    def send_alert_notifications(
        device_name: str,
        sensor_name: str,
        current_value: float,
        threshold_value: float,
        severity: str,
        user_phone: Optional[str],
        user_name: str,
        admin_email: Optional[str],
        admin_name: str,
        aquaculture_type: str,
        aquaculture_species: str
    ) -> dict:
        """
        Send alert notifications via SMS and Email
        
        Args:
            device_name (str): Name of the device that triggered the alert
            sensor_name (str): Name of the sensor
            current_value (float): Current sensor reading
            threshold_value (float): Threshold that was breached
            severity (str): Alert severity (critical, warning, info)
            user_phone (Optional[str]): User's phone number for SMS
            user_name (str): Name of the farm/device owner
            admin_email (Optional[str]): Admin email for notifications
            admin_name (str): Name of the admin
            aquaculture_type (str): Type of aquaculture (e.g., fish, crab)
            aquaculture_species (str): Species being farmed
            
        Returns:
            dict: Status of SMS and email sending
        """
        results = {
            "sms_sent": False,
            "email_sent": False,
            "sms_error": None,
            "email_error": None,
        }

        # Log alert trigger
        logger.info(f"🚨 [ALERT TRIGGERED] Device: {device_name} | Sensor: {sensor_name} | Severity: {severity}")
        logger.info(f"   Value: {current_value} | Threshold: {threshold_value} | User: {user_name}")

        # Format SMS message
        sms_message = (
            f"🚨 ALERT: {sensor_name.upper()} {severity.upper()}\n"
            f"Device: {device_name}\n"
            f"Species: {aquaculture_species}\n"
            f"Value: {current_value}\n"
            f"Threshold: {threshold_value}\n"
            f"Please check your farm immediately."
        )

        # Send SMS to user
        if user_phone:
            sms_sent = NotificationService.send_sms(user_phone, sms_message)
            results["sms_sent"] = sms_sent
            if not sms_sent:
                results["sms_error"] = "Failed to send SMS. Check Twilio configuration."
                logger.warning(f"⚠️ [SMS RETRY NEEDED] Alert notification failed for {user_name}")
            else:
                logger.info(f"✅ [ALERT SMS SENT] To: {user_name} ({user_phone})")
        else:
            results["sms_error"] = "No phone number available for user"
            logger.warning(f"⚠️ [SMS SKIPPED] No phone number for user: {user_name}")

        # Format HTML email for admin
        email_subject = f"🚨 {severity.upper()} ALERT: {sensor_name} Threshold Breach - {device_name}"
        guidance_html = NotificationService._build_guidance_html(sensor_name, current_value, threshold_value)
        email_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="background-color: {'#d4edda' if severity == 'warning' else '#f8d7da'}; padding: 20px; border-radius: 5px; margin-bottom: 20px;">
                    <h2 style="color: {'#155724' if severity == 'warning' else '#721c24'}; margin: 0;">
                        ⚠️ {severity.upper()} ALERT: {sensor_name} Threshold Breach
                    </h2>
                </div>

                <div style="background-color: #f9f9f9; padding: 20px; border-left: 4px solid {'#ffc107' if severity == 'warning' else '#dc3545'}; margin-bottom: 20px;">
                    <h3>Alert Details</h3>
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <td style="padding: 8px; font-weight: bold; width: 30%;">Device:</td>
                            <td style="padding: 8px;">{device_name}</td>
                        </tr>
                        <tr style="background-color: #fff;">
                            <td style="padding: 8px; font-weight: bold;">Sensor:</td>
                            <td style="padding: 8px;">{sensor_name.upper()}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Current Value:</td>
                            <td style="padding: 8px; color: #dc3545; font-weight: bold;">{current_value}</td>
                        </tr>
                        <tr style="background-color: #fff;">
                            <td style="padding: 8px; font-weight: bold;">Threshold:</td>
                            <td style="padding: 8px;">{threshold_value}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Severity:</td>
                            <td style="padding: 8px;"><strong>{severity.upper()}</strong></td>
                        </tr>
                        <tr style="background-color: #fff;">
                            <td style="padding: 8px; font-weight: bold;">Farm/User:</td>
                            <td style="padding: 8px;">{user_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Aquaculture Type:</td>
                            <td style="padding: 8px;">{aquaculture_type}</td>
                        </tr>
                        <tr style="background-color: #fff;">
                            <td style="padding: 8px; font-weight: bold;">Species:</td>
                            <td style="padding: 8px;">{aquaculture_species}</td>
                        </tr>
                    </table>
                </div>

                {guidance_html}

                <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin-bottom: 20px; border-left: 4px solid #ffc107;">
                    <strong>Action Required:</strong> Please check the device immediately and take corrective action if necessary.
                </div>

                <div style="border-top: 1px solid #ddd; padding-top: 20px; color: #666; font-size: 12px;">
                    <p>This is an automated alert from Fish Guard Dashboard. Please do not reply to this email.</p>
                    <p>To manage alerts, log in to your admin dashboard.</p>
                </div>
            </body>
        </html>
        """

        # Send email to admin
        if admin_email:
            email_sent = NotificationService.send_email(
                admin_email,
                email_subject,
                email_body,
                is_html=True
            )
            results["email_sent"] = email_sent
            if not email_sent:
                results["email_error"] = "Failed to send email. Check email configuration."
                logger.warning(f"⚠️ [EMAIL RETRY NEEDED] Alert notification failed for {admin_name}")
            else:
                logger.info(f"✅ [ALERT EMAIL SENT] To: {admin_name} ({admin_email})")
        else:
            results["email_error"] = "No admin email available"
            logger.warning(f"⚠️ [EMAIL SKIPPED] No admin email configured")

        # Summary log
        if results["sms_sent"] and results["email_sent"]:
            logger.info(f"✅ [ALERT COMPLETE] All notifications sent successfully for {device_name}")
        elif results["sms_sent"] or results["email_sent"]:
            logger.info(f"⚠️ [ALERT PARTIAL] Partial notifications sent for {device_name} (SMS: {results['sms_sent']}, Email: {results['email_sent']})")
        else:
            logger.error(f"❌ [ALERT FAILED] No notifications sent for {device_name}")

        return results

    @staticmethod
    def send_batch_alert_notifications(
        alerts_data: List[Dict],
        user_phone: Optional[str],
        user_name: str,
        admin_email: Optional[str],
        admin_name: str,
        device_name: str,
        aquaculture_type: str,
        aquaculture_species: str
    ) -> dict:
        """
        Send consolidated batch alert notifications for multiple alerts from one sensor reading
        
        Args:
            alerts_data (List[Dict]): List of alert dicts: {"sensor": str, "value": float, "threshold": float, "severity": str, "message": str}
            user_phone (Optional[str]): User's phone number
            user_name (str): User name
            admin_email (Optional[str]): Admin email
            admin_name (str): Admin name
            device_name (str): Device name
            aquaculture_type (str): Aquaculture type
            aquaculture_species (str): Species
            
        Returns:
            dict: Status of notifications
        """
        results = {
            "sms_sent": False,
            "email_sent": False,
            "sms_error": None,
            "email_error": None,
            "alerts_count": len(alerts_data)
        }

        if not alerts_data:
            logger.warning("⚠️ [BATCH ALERTS] No alerts to send")
            return results

        # Log batch alert
        logger.info(f"📊 [BATCH ALERTS] Processing {len(alerts_data)} alert(s) for {device_name}")

        # Create batch SMS message
        sms_lines = [f"🚨 ALERT SUMMARY ({len(alerts_data)} issues)"]
        sms_lines.append(f"Device: {device_name}")
        sms_lines.append(f"Species: {aquaculture_species}")
        sms_lines.append("=" * 40)
        
        for alert in alerts_data:
            sms_lines.append(f"• {alert['sensor'].upper()}: {alert['value']} (limit: {alert['threshold']})")
        
        sms_lines.append("=" * 40)
        sms_lines.append("Check dashboard for details immediately!")
        sms_message = "\n".join(sms_lines)

        # Send batch SMS
        if user_phone:
            sms_sent = NotificationService.send_sms(user_phone, sms_message)
            results["sms_sent"] = sms_sent
            if not sms_sent:
                results["sms_error"] = "Failed to send SMS"
                logger.warning(f"⚠️ [BATCH SMS FAILED] Could not send batch SMS to {user_name}")
            else:
                logger.info(f"✅ [BATCH SMS SENT] {len(alerts_data)} alert(s) to {user_name}")
        else:
            results["sms_error"] = "No phone number available"
            logger.warning(f"⚠️ [BATCH SMS SKIPPED] No phone for {user_name}")

        # Create batch email
        alert_rows = ""
        guidance_blocks = ""
        max_severity = "info"
        severity_colors = {"critical": "#dc3545", "warning": "#ffc107", "info": "#17a2b8"}
        
        for i, alert in enumerate(alerts_data, 1):
            if alert['severity'] == 'critical':
                max_severity = 'critical'
            elif alert['severity'] == 'warning' and max_severity != 'critical':
                max_severity = 'warning'
            
            severity_color = severity_colors.get(alert['severity'], "#17a2b8")
            bg_color = "#f9f9f9" if i % 2 == 0 else "#fff"
            alert_rows += f"""
            <tr style="background-color: {bg_color};">
                <td style="padding: 10px; border: 1px solid #ddd;">{i}</td>
                <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">{alert['sensor'].upper()}</td>
                <td style="padding: 10px; border: 1px solid #ddd;">{alert['value']}</td>
                <td style="padding: 10px; border: 1px solid #ddd;">{alert['threshold']}</td>
                <td style="padding: 10px; border: 1px solid #ddd;">
                    <span style="background-color: {severity_color}; color: white; padding: 4px 8px; border-radius: 3px; font-weight: bold;">
                        {alert['severity'].upper()}
                    </span>
                </td>
            </tr>
            """

            try:
                guidance_blocks += NotificationService._build_guidance_html(
                    alert.get("sensor", ""),
                    float(alert.get("value")),
                    float(alert.get("threshold")),
                )
            except Exception:
                pass

        bg_color = '#d4edda' if max_severity == 'warning' else '#f8d7da'
        text_color = '#155724' if max_severity == 'warning' else '#721c24'

        email_subject = f"🚨 BATCH ALERT ({len(alerts_data)} issues): {device_name} - {aquaculture_species}"
        email_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="background-color: {bg_color}; padding: 20px; border-radius: 5px; margin-bottom: 20px;">
                    <h2 style="color: {text_color}; margin: 0;">
                        ⚠️ {max_severity.upper()} ALERT: {len(alerts_data)} Threshold Violation(s)
                    </h2>
                </div>

                <div style="background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin-bottom: 20px; border-left: 4px solid #007bff;">
                    <h3 style="margin-top: 0;">📋 Device Information</h3>
                    <table style="width: 100%;">
                        <tr>
                            <td style="padding: 8px; font-weight: bold; width: 30%;">Device:</td>
                            <td style="padding: 8px;">{device_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Farm/User:</td>
                            <td style="padding: 8px;">{user_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Aquaculture Type:</td>
                            <td style="padding: 8px;">{aquaculture_type}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Species:</td>
                            <td style="padding: 8px;">{aquaculture_species}</td>
                        </tr>
                    </table>
                </div>

                <div style="margin-bottom: 20px;">
                    <h3>🚨 Alert Details (All {len(alerts_data)} Issues)</h3>
                    <table style="width: 100%; border-collapse: collapse; border: 1px solid #ddd;">
                        <thead>
                            <tr style="background-color: #007bff; color: white;">
                                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">#</th>
                                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Sensor</th>
                                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Current Value</th>
                                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Threshold</th>
                                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Severity</th>
                            </tr>
                        </thead>
                        <tbody>
                            {alert_rows}
                        </tbody>
                    </table>
                </div>

                {guidance_blocks}

                <div style="background-color: #fff3cd; padding: 15px; border-radius: 5px; margin-bottom: 20px; border-left: 4px solid #ffc107;">
                    <strong>⚠️ Action Required:</strong> Multiple parameters are out of threshold. Please check the device immediately and take corrective action.
                </div>

                <div style="border-top: 1px solid #ddd; padding-top: 20px; color: #666; font-size: 12px;">
                    <p><strong>Summary:</strong> {len(alerts_data)} sensor(s) have exceeded safe limits for {aquaculture_species}.</p>
                    <p>This is an automated batch alert from Fish Guard Dashboard. Please do not reply to this email.</p>
                    <p>Log in to your admin dashboard to acknowledge these alerts and take corrective measures.</p>
                </div>
            </body>
        </html>
        """

        # Send batch email
        if admin_email:
            email_sent = NotificationService.send_email(
                admin_email,
                email_subject,
                email_body,
                is_html=True
            )
            results["email_sent"] = email_sent
            if not email_sent:
                results["email_error"] = "Failed to send email"
                logger.warning(f"⚠️ [BATCH EMAIL FAILED] Could not send batch email to {admin_name}")
            else:
                logger.info(f"✅ [BATCH EMAIL SENT] {len(alerts_data)} alert(s) to {admin_name}")
        else:
            results["email_error"] = "No admin email available"
            logger.warning(f"⚠️ [BATCH EMAIL SKIPPED] No admin email configured")

        # Summary log
        if results["sms_sent"] and results["email_sent"]:
            logger.info(f"✅ [BATCH COMPLETE] All {len(alerts_data)} alert(s) sent successfully!")
        elif results["sms_sent"] or results["email_sent"]:
            logger.info(f"⚠️ [BATCH PARTIAL] Sent {len(alerts_data)} alert(s) via {('SMS' if results['sms_sent'] else '')} {('& Email' if results['email_sent'] else '').strip()}")
        else:
            logger.error(f"❌ [BATCH FAILED] Could not send {len(alerts_data)} alert(s)")

        return results
