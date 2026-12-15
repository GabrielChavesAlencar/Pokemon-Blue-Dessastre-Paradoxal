# frozen_string_literal: true
module PaldeaAreaZeroFinaleScene
  F=PaldeaAreaZeroFinale
  G=PaldeaAreaZeroStoryGate

  def self.bind_gates!(rows)
    raise ArgumentError, "Zero Lab already bound" if @gates
    raise ArgumentError, "Unexpected Zero Lab doors" unless rows.keys.sort==[:elevator,:leave_chamber]
    @gates=rows.transform_values { |row| row.freeze }.freeze
  end

  def self.elevator?(role,id,event)
    return false unless @gates && $game_map && $game_map.map_id==F::MAP && $game_player
    owned=@gates[role]
    return false unless owned && event && event.equal?($game_map.events[id]) &&
                         owned==[id,event.name,event.x,event.y] &&
                         (event.x-$game_player.x).abs+(event.y-$game_player.y).abs<=1
    role==:leave_chamber || ($PokemonGlobal && G.lab_allowed?($PokemonGlobal))
  end

  def self.act(role,id,event)
    return :locked unless $PokemonGlobal && defined?(PaldeaOpeningCovePath::A) &&
                          defined?(PaldeaOpeningCove::VERSION)
    # Return/credits remain deliberately sealed until the actual Mesagoza
    # destination has an independent signed arrival receipt.
    @bridge ||= F::NativeBridge.new(arrival: ->(_edition) { :retry })
    result=F.activate(world:$PokemonGlobal,role:role,id:id,event:event,subject:$game_map,
                      player:$game_player,edition:F.opening_edition($PokemonGlobal),bridge:@bridge)
    say = case result
          when :professor_won
            "O programa de defesa assumiu o controle da máquina do tempo."
          when :protocol_won
            "Seu companheiro venceu. O programa de defesa foi interrompido."
          when :outro_ready
            "O retorno à Academia ainda não está ligado nesta versão de teste."
          when :retry
            "A máquina continua ativa. Prepare-se para tentar novamente."
          when :locked
            role==:protocol ? "É preciso derrotar a inteligência artificial primeiro." : nil
          end
    pbMessage(say) if say
    result
  end
end
