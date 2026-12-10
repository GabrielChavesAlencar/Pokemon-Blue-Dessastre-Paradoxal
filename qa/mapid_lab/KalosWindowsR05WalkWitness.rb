# Read-only native Sycamore witness layered on the already-proven R04 walk.
module BlueKalosR05WalkWitness
  PARTNERS=[:BULBASAUR,:CHARMANDER,:SQUIRTLE].freeze

  def observe(t)
    r,m,b,call=t.self,t.method_id,t.binding,t.event==:call
    if r.equal?(BlueKalosCamphrier) && m==:r05_blocked && call
      need(pos.first==5099 && !BlueKalosCamphrier.r05_open? &&
           BlueKalosPostViola.r04_open? && !BlueKalosCamphrier.r06_open?, "Unexpected earlier R05 gate")
      mark(call ? "r05_before_partner_closed" : "r05_closed_dialog_complete","5099")
    elsif r.equal?(BlueKalosPostViola) && m==:reception && !call && t.return_value==true
      need(pos.first==5071 && BlueKalosPostViola.r04_open?,"Wrong Lab reception")
      mark("sycamore_reception","5071,301")
    elsif r.equal?(BlueKalosOpening) && m==:aquacorde_heal && !call && t.return_value==true
      p=$player.party
      need(pos.first==5004 && BlueKalosPostViola.r04_open? && p.size==1 &&
           p.first.species==:FENNEKIN && p.first.hp==p.first.totalhp,"Authentic healing was not witnessed")
      mark("after_viola_field_heal","5004,102")
    elsif r.equal?(BlueKalosPostViola) && m==:sycamore
      if call
        flags=BlueKalosOpening.flags
        need(pos.first==5071 && $player.party.size==1 && BlueKalosPostViola.ready? &&
             BlueKalosPostViola.r04_open? && !flags.key?("sycamore_won") &&
             !flags.key?("sycamore_partner") && !BlueKalosCamphrier.r05_open? &&
             !BlueKalosCamphrier.r06_open?, "Sycamore did not start at the honest pre-battle state")
        @sycamore=true
        @team_before_sycamore=$player.party.map(&:object_id)
        highest=$player.party.reject(&:egg?).map(&:level).max || 1
        @sycamore_level=if BlueCampaign.active?
          [[highest*(BlueCampaign.master? ? 90 : 70)/100,1].max,GameData::GrowthRate.max_level].min
        else
          10
        end
        mark("sycamore_npc","5071,302")
      else
        need(!BlueKalosCamphrier.r06_open?,"Later Route 6 opened early")
        if @marks["sycamore_defeat"]
          flags=BlueKalosOpening.flags
          need(t.return_value==false && !flags.key?("sycamore_won") && !flags.key?("sycamore_partner") &&
               !BlueKalosCamphrier.r05_open?, "Sycamore loss unlocked R05")
          mark("sycamore_route5_still_closed","true")
        elsif t.return_value==true
          need(@marks["sycamore_real_win"] && @marks["sycamore_partner_choice"] &&
               @marks["sycamore_new_party_member"] && BlueKalosCamphrier.r05_open?,
               "R05 became available without real win and partner receipt")
          mark("sycamore_route5_open","5071")
        end
        @sycamore=false
      end
    elsif @sycamore && r.is_a?(Battle::Scene) && m==:pbCommandMenuEx
      @sycamore_command=call
      if call
        battle=r.instance_variable_get(:@battle)
        side=Array(battle.instance_variable_get(:@opponent))
        trainer=side.first
        foe=battle.battlers[1]
        expected=PARTNERS.map { |id| [id,@sycamore_level] }
        need(side.size==1 && trainer && trainer.trainer_type==:BLUE_KALOS_SYCAMORE &&
             trainer.name=="Sycamore" && trainer.party.map { |mon| [mon.species,mon.level] }==expected &&
             expected.include?([foe.species,foe.level]),"Wrong live Sycamore trainer/roster")
        @sycamore_active_foes=(@sycamore_active_foes||[])|[foe.species]
        @sycamore_foe=foe.species
        mark("sycamore_actual_roster",expected.inspect)
        @sycamore_turn=(@sycamore_turn||0)+1
        mon=$player.party.first
        mark("sycamore_battle_turn_#{@sycamore_turn}",
             [mon.hp,mon.totalhp,0,r.instance_variable_get(:@lastCmd).first].join(","))
      else
        mark("sycamore_battle_selected_#{@sycamore_turn}",t.return_value)
      end
    elsif @sycamore && r.is_a?(Battle::Scene) && m==:pbFightMenu
      @sycamore_fight=call
      if call
        moves=r.instance_variable_get(:@battle).battlers.first.moves
        priority=@sycamore_foe==:BULBASAUR ? [:EMBER,:SCRATCH,:TACKLE] : [:SCRATCH,:TACKLE,:EMBER]
        choice=priority.filter_map { |id| moves.index { |move| move.id==id && move.pp>0 } }.first
        need(choice,"No ordinary usable attacking move")
        mark("sycamore_battle_attack_#{@sycamore_turn}",choice)
        mark("sycamore_legal_move_#{@sycamore_turn}",[moves[choice].id,@sycamore_foe].join(","))
      end
    elsif @sycamore && r.is_a?(Battle::Scene) && m==:pbUpdate && !call
      sprites=r.instance_variable_get(:@sprites)
      if @sycamore_command && (w=sprites["commandWindow"]) && w.visible
        mark("sycamore_battle_cursor_#{@sycamore_turn}_#{w.index}","visible")
      elsif @sycamore_fight && (w=sprites["fightWindow"]) && w.visible
        mark("sycamore_battle_move_#{@sycamore_turn}_#{w.index}","visible")
      end
    elsif @sycamore && r.is_a?(Battle) && m==:pbEndOfBattle && !call
      need(@marks["sycamore_actual_roster"] && [1,2].include?(r.decision) &&
           !BlueKalosCamphrier.r05_open?,"Sycamore did not reach normal Battle resolution")
      if r.decision==1
        need(@sycamore_active_foes.sort==PARTNERS.sort,"The physical battle did not encounter all three opponents")
        mark("sycamore_real_win","native")
      else
        mark("sycamore_defeat","native")
      end
      mark("sycamore_rival_return",r.decision==1 ? "victory" : "defeat")
    elsif @sycamore && r.equal?(BlueKalosPostViola) && m==:choose_partner
      if call
        flags=BlueKalosOpening.flags
        need(@marks["sycamore_real_win"] && flags["sycamore_won"]==true &&
             !flags.key?("sycamore_partner") && !BlueKalosCamphrier.r05_open?,
             "Partner selection bypassed real Sycamore victory")
        @sycamore_partner_wait=true
        @sycamore_partner_labels=PARTNERS.map { |id| GameData::Species.get(id).name } << _INTL("Escolher depois")
        mark("sycamore_partner_menu_pending","5071")
      else
        @sycamore_partner_wait=false
        if t.return_value==true
          mon=$player.party.last
          need(@marks.fetch("sycamore_partner_choice",false) &&
               $player.party.size==@team_before_sycamore.size+1 &&
               $player.party[0...-1].map(&:object_id)==@team_before_sycamore &&
               !@team_before_sycamore.include?(mon.object_id) && mon.species==:BULBASAUR && mon.level==10 &&
               BlueKalosOpening.flags["sycamore_partner"]=="BULBASAUR" &&
               BlueKalosCamphrier.r05_open? && !BlueKalosCamphrier.r06_open?,
               "Physical Sycamore reward didn't admit exactly one real partner")
          mark("sycamore_new_party_member","BULBASAUR,10,5071")
        end
      end
    elsif @sycamore_partner_wait && [:pbMessage,:pbShowCommands].include?(m) && !call
      choices=b.local_variables.map { |v| b.local_variable_get(v) }.find { |val| val.is_a?(Array) && val==@sycamore_partner_labels }
      if choices && t.return_value.is_a?(Integer)
        need(t.return_value==0 && @sycamore_partner_cursor==0,"Wrong physical Sycamore choice")
        mark("sycamore_partner_choice","0")
      end
    elsif @sycamore_partner_wait && m==:pbMessageDisplay && call
      wnd=b.local_variables.map { |v| b.local_variable_get(v) }.find { |val|
        defined?(Window_AdvancedTextPokemon) && val.is_a?(Window_AdvancedTextPokemon)
      }
      @sycamore_partner_prompt=wnd if wnd
    elsif @sycamore_partner_wait && m==:update && !call
      if r.equal?(@sycamore_partner_prompt) && !@marks["sycamore_partner_cursor0"] &&
         r.respond_to?(:pausing?) && r.pausing? && r.visible
        mark("sycamore_partner_prompt_pausing","text_waiting")
      elsif defined?(Window_CommandPokemon) && r.is_a?(Window_CommandPokemon) && r.visible &&
         r.instance_variable_get(:@commands)==@sycamore_partner_labels
        @sycamore_partner_cursor=r.index
        mark("sycamore_partner_cursor0","0") if r.index==0
      end
    elsif @sycamore_partner_wait && m==:pbConfirmMessage && call && @marks["sycamore_partner_choice"]
      mark("sycamore_partner_confirm","BULBASAUR")
    end
    super
    if !call && m==:update && @marks["sycamore_route5_open"] && !@marks["r06_not_unlocked_in_camphrier"] &&
       r.equal?($scene) && r.is_a?(Scene_Map) && $game_map.map_id==5022
      need(!BlueKalosCamphrier.r06_open?,"R06 opened prematurely in Camphrier")
      mark("r06_not_unlocked_in_camphrier","5022")
    end
  rescue StandardError => e
    File.binwrite(File.join(BlueKalosNativeWalk::ROOT,"error.txt"),e.full_message)
    exit! 1
  end
end
BlueKalosNativeWalk.singleton_class.prepend(BlueKalosR05WalkWitness)
