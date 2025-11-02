#!/bin/bash

function install_phrase_cli {
    # Install Phrase https://phraseapp.com/cli and add to your bash
    if [ `which phraseapp` ]
    then
        echo Phraseapp CLI found continuing...
    else
        if [[ "$OSTYPE" == "darwin"* ]]; then
            echo "Installing Phrase for macosx"
            brew tap phrase/brewed
            brew install phraseapp
        else
            echo "Installing Phrase for linux"
            sudo curl -fsSL -o /usr/local/bin/phraseapp https://github.com/phrase/phraseapp-client/releases/download/1.16.1/phraseapp_linux_amd64
            sudo chmod +x /usr/local/bin/phraseapp
        fi
    fi
}

install_phrase_cli()
