# One-time Nemona tutorial and reusable nurse at the approved outdoor Center.
# Wallet/material ledger is for Paldea QA only, not a replacement for other funds.
module PaldeaOpeningLosPlatos
  S=PaldeaOpeningSouthRoad
  A=S::L::A
  F=S::F
  MAP=8001
  NEMONA="Paldea: Nemona introduces the Los Platos Center [QA]".freeze
  NURSE="Paldea: Los Platos nurse [QA]".freeze
  WALLET="paldea_local_lp".freeze
  MATERIALS="paldea_local_materials".freeze
  TUTORIAL="los_platos_center_tutorial".freeze
  INTRO_LP=5000
  STARTER={"MANKEY_FUR"=>10,"RALTS_DUST"=>10,"WOOPER_SLIME"=>10}.freeze

  def self.owner?(map,event,id,name)
    map && map.map_id==MAP && F.owner?(map,event,id,name)
  end

  def self.ready?(global)
    S::L.viewed?(global)
  end

  def self.visited?(global)
    ready?(global) && A.current_state(global)[TUTORIAL]==true
  end

  def self.wallet(rows)
    lp=rows.fetch(WALLET,0)
    material=rows.fetch(MATERIALS,{})
    return nil unless lp.is_a?(Integer) && lp>=0 && material.is_a?(Hash) &&
                      material.all? { |id,count| id.is_a?(String) && count.is_a?(Integer) && count>=0 }
    [lp,material]
  end

  def self.tutorial(global:,map:,event:,id:,explain:)
    return :wrong_owner unless owner?(map,event,id,NEMONA)
    return :lookout_required unless ready?(global)
    return :already_visited if visited?(global)
    return :busy if @introducing
    rows=A.current_state(global)
    purse=wallet(rows)
    return :bad_wallet unless purse
    @introducing=true
    begin
      return :pending unless explain.call==true && A.current_state(global)==rows
      lp,materials=purse
      amounts=materials.merge(STARTER) { |_,before,added| before+added }.freeze
      global.instance_variable_set(A::STORE,rows.merge(TUTORIAL=>true,WALLET=>lp+INTRO_LP,
                                                        MATERIALS=>amounts).freeze)
      :visited
    ensure
      @introducing=false
    end
  end

  def self.heal(global:,map:,event:,id:,player:,confirm:,still_here:)
    return :wrong_owner unless owner?(map,event,id,NURSE)
    return :tutorial_required unless visited?(global)
    return :empty_party unless player && !player.party.empty?
    return :declined unless confirm.call
    return :wrong_owner unless still_here.call && owner?(map,event,id,NURSE)
    player.heal_party
    :healed
  end

  def self.on_nemona(id,event)
    status=tutorial(global:$PokemonGlobal,map:$game_map,event:event,id:id,explain:-> {
      pbMessage("Nemona: Aqui você pode recuperar sua equipe de graça. O balcão azul é a loja e o terminal é a Máquina de MTs.")
      pbMessage("Nemona: Para começar, tome 5.000 LP e alguns materiais para fabricar MTs.")
      true
    })
    status
  end

  def self.on_nurse(id,event)
    map=$game_map
    here=-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }
    return :wrong_owner unless here.call
    status=heal(global:$PokemonGlobal,map:map,event:event,id:id,player:$player,
                confirm:-> { pbConfirmMessage("Quer que eu cuide dos seus Pokémon?") },still_here:here)
    pbMessage("Sua equipe está recuperada! Volte sempre.") if status==:healed
    status
  end
end
