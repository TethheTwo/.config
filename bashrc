#
# ~/.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

alias ls='ls --color=auto'
alias grep='grep --color=auto'
PS1='[\u@\h \W]\$ '

# opencode
export PATH=/home/TethheTwo/.opencode/bin:$PATH

. "$HOME/.local/bin/env"

if [[ $- == *i* ]] && [[ -z "${FASTFETCH_SHOWN-}" ]] && [[ "${TERM_PROGRAM-}" == "ghostty" ]]; then
  export FASTFETCH_SHOWN=1
  fastfetch
fi
