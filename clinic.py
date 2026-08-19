import os
from dotenv import load_dotenv
import json
from pydantic import Field,BaseModel
import requests 
from groq import Groq



class Doctor:
    def __init__(self,name,specialty,availability):
        self.name = name
        self.specialty = specialty
        self._availability = availability



    def available_slots(self):
            free_slots = [free["datetime"] for free in self._availability if not free["booked_by"]]
            # return {"Doctor Name": self.name, 
            #         "Doctor Specialty" : self.specialty,
            #         "Available Dates": free_slots}
            return free_slots

    def is_slot_free(self,datetime_str):
         free_slots = self.available_slots()
         if datetime_str in free_slots:
              return True
         else:
              return False

    def book(self, datetime_str, patient_name):
        for slot in self._availability:
            if slot["datetime"] == datetime_str:
                if slot["booked_by"] is None:
                    slot["booked_by"] = patient_name
                    return f"{datetime_str} slot successfully booked!"
                else:
                    return f"{datetime_str} is already booked"
        return f"{datetime_str} is not a valid slot for {self.name}"


    def __str__(self):
        return f"Doctor Name: {self.name}, Specialty: {self.specialty}, Availability: {self._availability}"


    def __repr__(self):
        return f"Doctor(name={self.name}, specialty={self.specialty}, availability={self._availability})"





class Clinic:
    def __init__(self):
        self._doctors = []


    def load_from_file(self):
        try:
            with open("clinic.json" , "r") as c:
                loaded = json.load(c)
                for load in loaded:
                   name = load["name"]
                   specialty = load["specialty"]
                   availability = load["availability"]
                   self._doctors.append(Doctor(name, specialty, availability))
                return self._doctors
        except FileNotFoundError:
            return "No clinic data found. Please add doctors to the clinic first."


    def save_to_file(self):
        doctor_list = []
        for doctor in self._doctors:
            detail = {
                "name" : doctor.name,
                "specialty" : doctor.specialty,
                "availability" : doctor._availability
            }
            doctor_list.append(detail)
        with open("clinic.json" , "w") as c:
             json.dump(doctor_list, c, indent=2)

    def find_by_specialty(self,specialty):
        specific = [special for special in self._doctors if special.specialty.lower() == specialty.lower()]

        return specific

    def get_doctor(self,doctor_name):
         for doctor in self._doctors:
              if doctor.name.lower() == doctor_name.lower():
                   return doctor
              
         return None

              
                   
    
class FindDoctorsTool(BaseModel):
     specialty : str = Field(min_length=1,max_length=100)

class CheckAvailabilityTool(BaseModel):
     doctor_name : str = Field(min_length=1,max_length=120)
     date : str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")

class BookAppointmentTool(BaseModel):
        doctor_name : str = Field(min_length=1,max_length=120)
        datetime_str : str = Field(pattern=r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
        patient_name : str = Field(min_length=1,max_length=100)
     



  
clinic_data = Clinic()
clinic_data.load_from_file()


def find_doctors_tool(specialty):
    try:
        args = FindDoctorsTool(specialty=specialty)
    except Exception as e:
         return {"error" : f"Invalid Argument {e}"}


    doctors = clinic_data.find_by_specialty(args.specialty)

    if not doctors:
         
        return {"doctors" : [], "message" : "None Found"}
   
    return {"doctors" : [
        {"name" : d.name , "specialty" : d.specialty, "availability" : d.available_slots()} for d in doctors
    ]}

         
         

def check_availability_tool(doctor_name, date):
    try:
        args = CheckAvailabilityTool(doctor_name=doctor_name,date=date)

    except Exception as e:
        return {"error" : f"Invalid Argument {e}"}

    doctor = clinic_data.get_doctor(args.doctor_name)
    if doctor:
        available_slots = [slots for slots in doctor.available_slots() if slots.startswith(args.date)] 
        if len(available_slots) > 0:
            return {"doctor": doctor.name, "date": date, "available_slots": available_slots}
        return {"available_slots" : [], "message" : "None Found"}
    return {"error": "Doctor not found"}


def book_appointment_tool(doctor_name,datetime_str,patient_name):
    try:
        args = BookAppointmentTool(doctor_name=doctor_name,datetime_str=datetime_str,patient_name=patient_name)
    except Exception as e:
        return {"error":f"Invalid Argument: {e}"}

    doctor = clinic_data.get_doctor(args.doctor_name)
    if doctor:
        if doctor.is_slot_free(args.datetime_str):
            try:
                doctor.book(datetime_str, patient_name)
                clinic_data.save_to_file()
                return {"success": True, "message": f"Appointment booked with {doctor.name} on {args.datetime_str} for {args.patient_name}"}
            except Exception as e:
                return {"error": f"Booking failed: {e}"}
        else:
            return {"error": f"{args.datetime_str} is not available for {doctor.name}"}
    return {"error": f"Doctor {args.doctor_name} not found in the clinic."}

print(check_availability_tool("Dr. Sarah Ahmed","2026-08-20"))
print(book_appointment_tool("Dr. Sarah Ahmed","2026-08-20 09:00","Muhammad Saad Khan"))



tools = [
    {
        "type": "function",
        "function": {
            "name": "find_doctors_tool",
            "description": "Search for doctors by their medical specialty. Returns a list of doctors matching the specialty along with their available appointment slots.",
            "parameters": {
                "type": "object",
                "properties": {
                    "specialty": {
                        "type": "string",
                        "description": "The medical specialty to search for, e.g. 'Cardiologist', 'Dermatologist'"
                    }
                },
                "required": ["specialty"]
            }
        }
    },
        {
        "type": "function",
        "function": {
            "name": "check_availability_tool",
            "description": "Check what appointment slots a specific doctor has available on a given date. Use this after finding a doctor by specialty, when the patient wants to see available times on a particular day before booking.",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_name": {
                        "type": "string",
                        "description": "The doctor name to search for, e.g. 'Dr. Sarah Ahmed', 'Dr. Imran Malik'"
                    },
                    "date":{
                        "type":"string",
                        "description": "The date to scheck availabilty for in YYYY-MM-DD, e.g. 2026-08-20"
                    }
                },
                "required": ["doctor_name","date"]
            }
        }
    },
    {
            "type": "function",
            "function": {
                "name": "book_appointment_tool",
                "description": "Book an appointment with a specific doctor at an exact date and time for a patient. Use this only after confirming the doctor exists, the slot is available, and you have the patient's full name. The datetime must be a specific slot (date and time), not a whole day",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "doctor_name": {
                            "type": "string",
                            "description": "The doctor name on which the appointment will be made, e.g. 'Dr. Sarah Ahmed', 'Dr. Imran Malik'"
                        },
                        "datetime_str":{
                            "type":"string",
                            "description": "The datetime used for booking, in format YYYY-MM-DD HH:MM e.g. 2026-08-20 11:00"
                        },
                        "patient_name":{
                            "type":"string",
                            "description": "The name of the patient on whose name the booking will be made"
                        }
                    },
                    "required": ["doctor_name","datetime_str","patient_name"]
                }
            }
        }
    
]


load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

messages =[{
        "role": "system",
        "content": "You are a helpful clinic receptionist assistant. You help patients find doctors, check availability, and book appointments. Only use tools when the patient's request clearly calls for it — otherwise chat normally. Always confirm the patient's name before booking an appointment.Don't halucinate doctors by yourslef. Instead of offering the patient doctors, confirm from the patient the specialtythey want to use. And then search it and only confirm if it exists."
    }]

while True:
    user_input = input("You: ")
    if user_input.lower() in ["quit", "exit"]:
        print("Goodbye!")
        break

    messages.append({"role": "user", "content": user_input})

    try:
        response = client.chat.completions.create(
            messages=messages,
            model="openai/gpt-oss-120b",
            tools=tools,
        )
    except Exception as e:
        print(f"AI request failed: {e}")
        messages.pop()
        continue

    ai_message = response.choices[0].message
    messages.append(ai_message)

    # NEW — check if the AI asked to call any tools
    if ai_message.tool_calls:
        # NEW — for each tool call requested, actually run it
        for tool_call in ai_message.tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)

            # NEW — call the matching real function
            if function_name == "find_doctors_tool":
                result = find_doctors_tool(**function_args)
            elif function_name == "check_availability_tool":
                result = check_availability_tool(**function_args)
            elif function_name == "book_appointment_tool":
                result = book_appointment_tool(**function_args)
            else:
                result = {"error": f"Unknown function {function_name}"}

            # NEW — add the tool's result back into the conversation
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result),
            })

        # NEW — call the AI AGAIN, now that it has the real data
        final_response = client.chat.completions.create(
            messages=messages,
            model="openai/gpt-oss-120b",
            tools=tools,
        )
        final_message = final_response.choices[0].message
        messages.append(final_message)
        print(f"AI: {final_message.content}")

    else:
        # normal text reply, no tools involved
        print(f"AI: {ai_message.content}")