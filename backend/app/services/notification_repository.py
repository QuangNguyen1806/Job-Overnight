
class InMemoryNotificationRepository:

    def __init__(self):

        self.users = {}
        self.applications = {}
        self.check_ins = {}


    def addUser(self, user):

        self.users[user["user_id"]] = user


    def getUser(self, user_id):

        return self.users.get(user_id)


    def addApplication(self, application):

        self.applications[
            application["application_id"]
        ] = application


    def getApplication(self, application_id):

        return self.applications.get(application_id)


    def saveCheckin(self, checkin):

        self.check_ins[
            checkin["check_in_id"]
        ] = checkin

        return checkin


    def getCheckin(self, checkin_id):

        return self.check_ins.get(checkin_id)


    def getUserCheckins(self, user_id):

        return [
            checkin
            for checkin in self.check_ins.values()
            if checkin["user_id"] == user_id
        ]


    def getDueCheckins(self, current_time):

        return [
            checkin
            for checkin in self.check_ins.values()

            if checkin["completion_status"] == "pending"

            and checkin["due_date"] <= current_time
        ]
