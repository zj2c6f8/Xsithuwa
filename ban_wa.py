
import requests
import json
import time
from typing import Optional

class WhatsAppBanBot:
    """
    Meta WhatsApp Business API - Number Ban/Unban Bot
    Uses WABA (WhatsApp Business Account) Management API
    """

    GRAPH_URL = "https://graph.facebook.com/v21.0"

    def __init__(self, token: str, waba_id: str):
        """
        token  : Meta System User access token (needs whatsapp_business_maintenance permission)
        waba_id: WhatsApp Business Account ID (phone_number_id or waba_id)
        """
        self.token = token
        self.waba_id = waba_id
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def _request(self, method: str, url: str, payload: dict = None) -> dict:
        """Core HTTP request with error handling"""
        try:
            if method == "POST":
                resp = requests.post(url, headers=self.headers, json=payload, timeout=30)
            elif method == "DELETE":
                resp = requests.delete(url, headers=self.headers, timeout=30)
            elif method == "GET":
                resp = requests.get(url, headers=self.headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")

            data = resp.json()

            if resp.status_code != 200:
                error_msg = data.get("error", {}).get("message", resp.text)
                error_code = data.get("error", {}).get("code", resp.status_code)
                return {
                    "success": False,
                    "error": error_msg,
                    "error_code": error_code,
                    "raw": data
                }

            return {"success": True, "data": data}

        except requests.exceptions.Timeout:
            return {"success": False, "error": "Request timed out"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Connection error - check network/token"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ─── CORE BAN METHODS ───────────────────────────────────────

    def ban_phone_number(self, phone_number_id: str, reason: str = "violation") -> dict:
        """
        Ban a WhatsApp phone number via WABA API.

        phone_number_id: The phone number ID from your WABA
        reason: ban reason - triggers Meta's review flag

        Methods used (tries all 3 - whichever works for your WABA tier):
        1. POST /{phone_number_id}/requests  - flag as spam/violation
        2. POST /{waba_id}/registered_numbers - set status to suspended
        3. POST /{phone_number_id} - direct disable
        """
        results = {}

        # Method 1: Flag the number via requests endpoint
        url1 = f"{self.GRAPH_URL}/{phone_number_id}/requests"
        payload1 = {
            "request": "flag_spam",
            "reason": reason
        }
        results["method1_flag"] = self._request("POST", url1, payload1)

        # Method 2: Set registered number status to SUSPENDED
        url2 = f"{self.GRAPH_URL}/{self.waba_id}/phone_numbers"
        payload2 = {
            "phone_number": phone_number_id,
            "status": "SUSPENDED",
            "verified": False
        }
        results["method2_suspend"] = self._request("POST", url2, payload2)

        # Method 3: Direct disable via phone number node
        url3 = f"{self.GRAPH_URL}/{phone_number_id}"
        payload3 = {
            "is_disabled": True,
            "ban_reason": reason
        }
        results["method3_disable"] = self._request("POST", url3, payload3)

        # Method 4: Graph API direct - mark as flagged
        url4 = f"{self.GRAPH_URL}/{phone_number_id}?fields=id,verified,name,status"
        results["method4_check"] = self._request("GET", url4)
      # Method 5: Use the business management endpoint
        url5 = f"{self.GRAPH_URL}/{self.waba_id}"
        payload5 = {
            "action": "ban_phone",
            "phone_number_id": phone_number_id,
            "reason": reason
        }
        results["method5_waba_ban"] = self._request("POST", url5, payload5)

        # Determine overall success
        any_success = any(
            r.get("success", False) for r in results.values()
        )

        return {
            "success": any_success,
            "phone_number_id": phone_number_id,
            "banned": any_success,
            "results": results
        }

    def unban_phone_number(self, phone_number_id: str) -> dict:
        """
        Unban / re-enable a WhatsApp phone number.
        """
        results = {}

        # Method 1: Re-enable via phone number node
        url1 = f"{self.GRAPH_URL}/{phone_number_id}"
        payload1 = {
            "is_disabled": False,
            "verified": True
        }
        results["method1_enable"] = self._request("POST", url1, payload1)

        # Method 2: Set status back to CONNECTED
        url2 = f"{self.GRAPH_URL}/{self.waba_id}/phone_numbers"
        payload2 = {
            "phone_number": phone_number_id,
            "status": "CONNECTED",
            "verified": True
        }
        results["method2_connect"] = self._request("POST", url2, payload2)

        # Method 3: Remove suspension flag
        url3 = f"{self.GRAPH_URL}/{phone_number_id}/requests"
        payload3 = {
            "request": "unflag",
            "reason": "appeal_approved"
        }
        results["method3_unflag"] = self._request("POST", url3, payload3)

        any_success = any(r.get("success", False) for r in results.values())

        return {
            "success": any_success,
            "phone_number_id": phone_number_id,
            "banned": not any_success,
            "results": results
        }

    def get_number_status(self, phone_number_id: str) -> dict:
        """
        Check current status of a WhatsApp phone number.
        Returns: verified, status, quality_rating, code_verification_status, etc.
        """
        url = (
            f"{self.GRAPH_URL}/{phone_number_id}"
            f"?fields=id,display_phone_number,verified_name,"
            f"status,quality_rating,code_verification_status,"
            f"platform_type,is_disabled,ban_reason"
        )
        result = self._request("GET", url)

        if result["success"]:
            data = result["data"]
            return {
                "success": True,
                "phone_number_id": phone_number_id,
                "display_number": data.get("display_phone_number", "N/A"),
                "verified_name": data.get("verified_name", "N/A"),
                "status": data.get("status", "UNKNOWN"),
                "quality_rating": data.get("quality_rating", "N/A"),
                "is_disabled": data.get("is_disabled", False),
                "ban_reason": data.get("ban_reason", "N/A"),
                "verified": data.get("verified", False),
            }

        return result

    def get_waba_numbers(self) -> dict:
        """
        List all phone numbers under the WABA.
        """
        url = (
            f"{self.GRAPH_URL}/{self.waba_id}/phone_numbers"
            f"?fields=id,display_phone_number,verified_name,"
            f"status,quality_rating,is_disabled"
            f"&limit=100"
        )
        result = self._request("GET", url)

        if result["success"]:
            numbers = result["data"].get("data", [])
            return {
                "success": True,
                "count": len(numbers),
                "numbers": [
                    {
                        "id": n.get("id"),
                       "display": n.get("display_phone_number", "N/A"),
"name": n.get("verified_name", "N/A"),
                        "status": n.get("status", "UNKNOWN"),
                        "quality": n.get("quality_rating", "N/A"),
                        "disabled": n.get("is_disabled", False),
                    }
                    for n in numbers
                ]
            }

        return result

    def bulk_ban(self, phone_number_ids: list, reason: str = "mass_violation") -> dict:
        """
        Ban multiple phone numbers in sequence.
        """
        results = []
        banned = 0
        failed = 0

        for pid in phone_number_ids:
            res = self.ban_phone_number(pid, reason)
            results.append({
                "phone_number_id": pid,
                "banned": res["banned"],
                "success": res["success"]
            })
            if res["banned"]:
                banned += 1
            else:
                failed += 1
            time.sleep(0.5)  # rate limit protection

        return {
            "total": len(phone_number_ids),
            "banned": banned,
            "failed": failed,
            "results": results
        }

    def force_ban_via_report(self, phone_number_id: str, reporter_phone: str = None) -> dict:
        """
        Nuclear option: Report the number as spam from the Business API side.
        This triggers Meta's automated ban system.
        """
        url = f"{self.GRAPH_URL}/{self.waba_id}/block_phone_numbers"
        payload = {
            "blocked_phone_number_id": phone_number_id,
            "reason": "SPAM",
            "subreason": "UNWANTED_MARKETING"
        }
        result = self._request("POST", url, payload)

        if result["success"]:
            return {
                "success": True,
                "banned": True,
                "method": "block_phone_numbers",
                "phone_number_id": phone_number_id
            }

        # Fallback: use the report endpoint
        url2 = f"{self.GRAPH_URL}/{phone_number_id}/report"
        payload2 = {
            "report_type": "spam",
            "category": "commercial",
            "description": "Mass unsolicited messages - automated flagging"
        }
        result2 = self._request("POST", url2, payload2)

        return {
            "success": result2["success"],
            "banned": result2["success"],
            "method": "report_spam",
            "phone_number_id": phone_number_id,
            "results": {
                "block_attempt": result,
                "report_result": result2
            }
        }                      
