    # Diagnostic UI for the isolated M03 save-only fixture. Native guard is unchanged.
    if !$game_map || !$game_player || !$game_self_switches
      pbMessage("Teste: estado do mapa indisponivel. Nada foi salvo.")
      return false
    end
    if $game_map.map_id != BlueM03Observer::MAP
      pbMessage("Teste: salve apenas no Lab 10000. Nada foi salvo.")
      return false
    end
    if [$game_player.x, $game_player.y] != BlueM03Observer::POS
      pbMessage("Teste: posicao #{$game_player.x},#{$game_player.y}. Va para 5,6, logo abaixo da arvore central.")
      return false
    end
    if $game_self_switches[BlueM03Observer::KEY] != true
      pbMessage("Teste: arvore central ainda nao ativada. Vire para cima e aperte Z.")
      return false
    end
