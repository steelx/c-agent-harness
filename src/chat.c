
#include "chat.h"
#include "cJSON.h"
#include <stdlib.h>


bool say(cJSON *history, const char *role, const char *text)
{
  cJSON* message = cJSON_CreateObject();

  if (!message || !history) goto failure;

  if (
    !cJSON_AddStringToObject(message, "role", role) ||
    !cJSON_AddStringToObject(message, "content", text) ||
    !cJSON_AddItemToArray(history, message)
  ) {
    goto failure;
  }

  return true;

failure:
  cJSON_Delete(message);
  return false;
}

cJSON *new_chat(void)
{
  cJSON *history = cJSON_CreateArray();
  if (!history || !say(history, "system", "Answer briefly. Use eveidence for file questions."))
  {
    cJSON_Delete(history);
    return NULL;
  }

  return history;
}

char *encode(const cJSON *history, const char *model)
{
  cJSON *body = cJSON_CreateObject();
  char *json = NULL;

  if (
    body && cJSON_AddStringToObject(body, "model", model) &&
    cJSON_AddBoolToObject(body, "stream", false) &&
    cJSON_AddItemReferenceToObject(body, "messages", (cJSON *)history)
  )
  {
    json = cJSON_PrintUnformatted(body);
  }

  cJSON_Delete(body);
  return json;
}










