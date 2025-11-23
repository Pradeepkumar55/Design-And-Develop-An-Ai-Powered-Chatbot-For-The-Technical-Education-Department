from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

class ActionHandleCollegeQuery(Action):
    def name(self) -> Text:
        return "action_handle_college_query"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        intent = tracker.latest_message['intent'].get('name')
        
        if intent == "dress_code":
            dispatcher.utter_message(response="utter_dress_code")
        elif intent == "hours":
            dispatcher.utter_message(response="utter_hours")
        elif intent == "course":
            dispatcher.utter_message(response="utter_course")
        elif intent == "admission":
            dispatcher.utter_message(response="utter_admission")
        elif intent == "facilities":
            dispatcher.utter_message(response="utter_facilities")
        elif intent == "event":
            dispatcher.utter_message(response="utter_event")
        else:
            # Default response if intent is not specifically handled
            dispatcher.utter_message(text="I'm sorry, I'm not sure how to help with that. Could you try rephrasing your question?")
        
        return []
