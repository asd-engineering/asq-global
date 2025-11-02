#!/bin/bash

VERSION=$(jq '.' version.json)

_update=$( jq ". += { \"GIT_LAST_COMMIT\" : \"$GIT_LAST_COMMIT\" }" <<< "${VERSION}" )
_update=$( jq ". += { \"GIT_FIRST_COMMIT_DATE\" : \"$GIT_FIRST_COMMIT_DATE\" }" <<< "${_update}" )
_update=$( jq ". += { \"GIT_LAST_COMMIT_DATE\" : \"$GIT_LAST_COMMIT_DATE\" }" <<< "${_update}" )
_update=$( jq ". += { \"JIRA_BRANCH_ISSUE\" : \"$JIRA_BRANCH_ISSUE\" }" <<< "${_update}" )
_update=$( jq ". += { \"GIT_FLOW\" : \"$GIT_FLOW\" }" <<< "${_update}" )
_update=$( jq ". += { \"GIT_AUTHOR\" : \"$GIT_AUTHOR\" }" <<< "${_update}" )
_update=$( jq ". += { \"BRANCH_TAGS\" : \"$BRANCH_TAGS\" }" <<< "${_update}" )

# Create Jira issue array
IFS=' ' read -a arrray_issues <<< "$JIRA_ISSUES"
IFS=','
issue_array_object=$(echo "${arrray_issues[@]}" | jq -s "{JIRA_ISSUES: .}" )
_update=$( jq ". += $issue_array_object" <<< "${_update}" )

# Update version file
jq -n "$_update" > version.json
