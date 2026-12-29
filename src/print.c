/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   print.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: daogawa <daogawa@student.42tokyo.jp>       +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/10/13 21:31:13 by daogawa           #+#    #+#             */
/*   Updated: 2026/10/13 21:31:14 by daogawa          ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion.h"

void print_status(t_table *table, t_print_status status, int coder_id)
{
    pthread_mutex_lock(&table->print_lock);
    if (is_stopped(table))
    {
        pthread_mutex_unlock(&table->print_lock);
        return;
    }
    if (status == TAKEN_DONGLE){
        printf("%lld %d has taken a dongle\n", get_process_time(table), coder_id + 1);
        printf("%lld %d has taken a dongle\n", get_process_time(table), coder_id + 1);
    } else if (status == COMPILING){
        printf("%lld %d is compiling\n", get_process_time(table), coder_id + 1);
    } else if (status == DEBUGGING){
        printf("%lld %d is debugging\n", get_process_time(table), coder_id + 1);
    } else if (status == REFACTORING){
        printf("%lld %d is refactoring\n", get_process_time(table), coder_id + 1);
    } else if (status == BURNED_OUT){
        printf("%lld %d burned out\n", get_process_time(table), coder_id + 1);
        set_stopped(table);
    }
	pthread_mutex_unlock(&table->print_lock);
}
