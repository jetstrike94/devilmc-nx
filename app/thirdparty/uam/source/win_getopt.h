#pragma once
// shadow-nx (2026-12-12): getopt_long for the PC uam built with Visual Studio's clang (the MSVC C library has no
// getopt.h). Enough for main.cpp: short options with arguments ("o:"), "--name=value", "--name value", options before
// the one file argument. GPL-3.0 with the rest of the port's sources.
#include <string.h>

#define no_argument 0
#define required_argument 1

struct option
{
	const char* name;
	int has_arg;
	int* flag;
	int val;
};

static char* optarg = NULL;
static int optind = 1;

static inline int getopt_long(int argc, char* const argv[], const char* shortopts, const struct option* longopts, int* longindex)
{
	optarg = NULL;
	if (optind >= argc || argv[optind][0] != '-' || argv[optind][1] == '\0')
		return -1;
	const char* arg = argv[optind];
	if (arg[1] == '-')
	{
		if (arg[2] == '\0') { optind++; return -1; }
		const char* name = arg + 2;
		const char* eq = strchr(name, '=');
		size_t len = eq ? (size_t)(eq - name) : strlen(name);
		for (int i = 0; longopts[i].name; i++)
		{
			if (strlen(longopts[i].name) != len || strncmp(longopts[i].name, name, len) != 0)
				continue;
			if (longindex) *longindex = i;
			optind++;
			if (longopts[i].has_arg == required_argument)
			{
				if (eq) optarg = (char*)eq + 1;
				else if (optind < argc) optarg = argv[optind++];
				else return '?';
			}
			if (longopts[i].flag) { *longopts[i].flag = longopts[i].val; return 0; }
			return longopts[i].val;
		}
		optind++;
		return '?';
	}
	char c = arg[1];
	const char* spec = strchr(shortopts, c);
	optind++;
	if (!spec) return '?';
	if (spec[1] == ':')
	{
		if (arg[2] != '\0') optarg = (char*)arg + 2;
		else if (optind < argc) optarg = argv[optind++];
		else return '?';
	}
	return c;
}
