/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   main.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: daogawa <daogawa@student.42tokyo.jp>       +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/10/04 03:24:42 by daogawa           #+#    #+#             */
/*   Updated: 2026/10/04 03:49:38 by daogawa          ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion.h"


typedef enum {
	ARG_ERR,
	PARSE_ERR,
	SIMULATION_END
} t_err;

const char *get_error_message(t_err err)
{
	static const char *const messages[] ={
		[ARG_ERR] = "Insufficient number of arguments\n",
		[PARSE_ERR] = "Invalid arguments included\n",
		[SIMULATION_END] = "Simulation ended\n"
	};

	if (err < 0 || err >= SIMULATION_END + 1)
		return ("Unknown error\n");
	return (messages[err]);
}

char ARG_ERR_MESSAGE[] = "Insufficient number of aruguments\n";
char PARSE_ERR_MESSAGE[] = "Invalid arguments included\n";
char SIMULATION_END_MESSAGE[] = "Simulation ended\n";

static void set_start_time(t_table *table)
{
	long start_time;
	start_time = get_current_time();
	table->start_time = start_time;
}

int	main(int argc, char	**argv)
{
	t_table	table;
	set_start_time(&table);
	if (argc != 9)
		return (write(2, get_error_message(0), strlen(get_error_message(0))), 1);
	if (parse_arg(argc, argv, &table) != 0)
		return (write(2, get_error_message(1), strlen(get_error_message(1))), 1);
	if (run_simulation(&table))
	{
		write(2, get_error_message(SIMULATION_END), strlen(get_error_message(SIMULATION_END)));
		if (table.dongles != NULL)
			free(table.dongles);
		if (table.coders != NULL)
		{
			destroy_coders(&table, table.thread_create_count);
			free(table.coders);
		}
		clean_table(&table);
		return (1);
	}
	clean_table(&table);
	destroy_coders(&table, table.thread_create_count);
	free(table.coders);
	free(table.dongles);
    return (0);
}
