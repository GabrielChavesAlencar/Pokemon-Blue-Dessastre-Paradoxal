# Read-only native Sycamore witness layered on the already-proven R04 walk.
module BlueKalosR05WalkWitness
  PARTNERS=[:BULBASAUR,:CHARMANDER,:SQUIRTLE].freeze

  def top_potion_menu?(cmds)
    # Exact interactive menu from native Windows 48610126560, Section088;
    # reopening native app with a different store layout needs new evidence.
    cmds==["I'm here to buy","I'm here to sell","No, thanks"]
  end

  def potion_shop_key(key)
    "#{key}_v#{@potion_visits}"
  end

  def potion_shop_mark(key,value)
    mark(potion_shop_key(key),value)
  end

  def potion_shop_seen?(key)
    @marks[potion_shop_key(key)]
  end

  def shop_ui_trace(t,r,m,b,call)
    return unless @potion_shop
    if [:pbPokemonMart,:pbShowCommands,:pbMessageDisplay,:pbBuyScreen,:pbStartBuyScene,
        :pbChooseBuyItem,:pbChooseNumber,:pbConfirm,:pbConfirmMessage].include?(m)
      args=b.local_variables
      menus=args.map { |k| b.local_variable_get(k) }.find { |v|
        v.is_a?(Array) && v.length.between?(2,4) &&
          v.all? { |x| x.is_a?(String) && x.length<30 }
      }
      v=[m.to_s,call ? "call" : "return",r.class.name,File.basename(t.path),t.lineno,menus]
      if menus && top_potion_menu?(menus) && call
        @potion_commands=menus
      end
      @shop_ui_events||={}
      key=v[0,4]
      if @shop_ui_events.length<24 && !@shop_ui_events[key]
        @shop_ui_events[key]=true
        potion_shop_mark("r05_shop_trace_%02d" % @shop_ui_events.size,v.inspect)
      end
    end
  rescue StandardError => e
    potion_shop_mark("r05_shop_trace_error",e.class)
  end

  def potion_receipts(t,r,m,b,call)
    if r.equal?(BlueKalosOpening) && m==:supply_shop
      item=b.local_variable_defined?(:item) && b.local_variable_get(:item)
      if item==:POTION
        if call
          need(pos.first==5004 && $game_map.events.key?(104) &&
               BlueKalosPostViola.r04_open? && !BlueKalosCamphrier.r05_open?,
               "Potion purchase not from the original Aquacorde seller")
          @potion_visits=(@potion_visits||0)+1
          need([1,2,3].include?(@potion_visits) &&
               $bag.quantity(:POTION)==@potion_visits-1 &&
               $player.money>=300*(4-@potion_visits),"Not enough earned in-game funds or unexpected prior Potion count")
          @potion_shop=true
          @potion_count_before=$bag.quantity(:POTION)
          @potion_money_before=$player.money
          @potion_shop_scene=@potion_top_prompt=@potion_commands=nil
          @potion_item_selected=@potion_waiting_item=false
          @shop_ui_events={}
          potion_shop_mark("r05_potion_shop","5004,104")
        else
          need(potion_shop_seen?("r05_potion_paid") && $bag.quantity(:POTION)==@potion_count_before+1 &&
               @potion_money_before-$player.money==300,"The native seller did not sell exactly one Potion for 300")
          @potion_shop=false
          potion_shop_mark("r05_potion_shop_closed","5004")
        end
      end
    elsif @potion_shop && m==:pbChooseBuyItem
      if call
        @potion_shop_scene=r
        @potion_waiting_item=true
      else
        @potion_waiting_item=false
        if !potion_shop_seen?("r05_potion_paid") && t.return_value
          need(t.return_value==:POTION,"Market selected something other than Potion")
          @potion_item_selected=true
          potion_shop_mark("r05_potion_stock_chosen","POTION")
        end
      end
    elsif @potion_shop && m==:pbChooseNumber && !call && @potion_item_selected &&
          !potion_shop_seen?("r05_potion_paid")
      need(t.return_value==1,"Unexpected purchase quantity")
      potion_shop_mark("r05_potion_quantity","1")
    elsif @potion_shop && [:pbConfirm,:pbConfirmMessage].include?(m) && @potion_item_selected &&
          !potion_shop_seen?("r05_potion_paid")
      if call
        potion_shop_mark("r05_potion_confirm","POTION")
      elsif t.return_value==true
        potion_shop_mark("r05_potion_confirmed","1")
      end
    elsif @potion_shop && m==:pbMessageDisplay && call && !potion_shop_seen?("r05_potion_top_buy")
      wnd=b.local_variables.map { |v| b.local_variable_get(v) }.find { |val|
        defined?(Window_AdvancedTextPokemon) && val.is_a?(Window_AdvancedTextPokemon)
      }
      @potion_top_prompt=wnd if wnd
    elsif @potion_shop && [:pbUpdate,:update].include?(m) && !call
      if r.equal?(@potion_top_prompt) && !potion_shop_seen?("r05_potion_top_buy") &&
         r.respond_to?(:pausing?) && r.pausing? && r.visible
        potion_shop_mark("r05_potion_top_waiting","text")
      elsif r.respond_to?(:visible) && r.visible && r.respond_to?(:index)
        cmds=r.instance_variable_get(:@commands)
        cmds=r.commands if !cmds.is_a?(Array) && r.respond_to?(:commands)
        if (cmds && cmds==@potion_commands) || top_potion_menu?(cmds)
          potion_shop_mark("r05_potion_top_buy",r.index) if !potion_shop_seen?("r05_potion_paid") && r.index==0
          potion_shop_mark("r05_potion_top_exit",r.index) if potion_shop_seen?("r05_potion_paid") && !@potion_waiting_item
        end
      end
      if @potion_waiting_item && r.equal?(@potion_shop_scene)
        sprites=r.instance_variable_get(:@sprites)
        list=sprites && (sprites["itemwindow"] || sprites["itemlist"])
        if list && list.visible && list.active
          stock=r.instance_variable_get(:@stock)
          item=list.respond_to?(:item) ? list.item : (stock.is_a?(Array) ? stock[list.index] : nil)
          if item==:POTION
            potion_shop_mark(potion_shop_seen?("r05_potion_paid") ? "r05_potion_stock_exit" : "r05_potion_stock_visible","POTION")
          end
        end
      end
    end
    if @potion_shop && !potion_shop_seen?("r05_potion_paid") && potion_shop_seen?("r05_potion_confirmed") &&
       $bag.quantity(:POTION)==@potion_count_before+1 && @potion_money_before-$player.money==300
      potion_shop_mark("r05_potion_paid",[1,@potion_money_before-$player.money].join(","))
    end
    if @sycamore && defined?(PokemonBag_Scene) && r.is_a?(PokemonBag_Scene) && m==:pbChooseItem
      if call
        w=r.instance_variable_get(:@sprites)["itemlist"]
        need(w && w.item==:POTION && $bag.quantity(:POTION)>0,"Wrong native battle bag item")
        mark("sycamore_battle_item_#{@sycamore_turn}","POTION")
      elsif t.return_value==:POTION
        @r05_using_potion=true
        @r05_pre_potion_hp=$player.party.first.hp
        mark("r05_potion_battle_chosen_#{@sycamore_turn}",@r05_pre_potion_hp)
      end
    end
    return unless @sycamore && @r05_using_potion && !call
    if r.is_a?(Pokemon) && r.equal?($player.party.first) && m==:hp=
      hp=r.hp
      if hp>@r05_pre_potion_hp
        increase=hp-@r05_pre_potion_hp
        need(increase<=20,"Potion restored more than 20 native HP")
        mark("r05_potion_native_heal_#{@sycamore_turn}",[@r05_pre_potion_hp,hp,increase].join(","))
        @froakie_heals=(@froakie_heals||0)+1 if froakie_safety?
        if froakie_safety? && @sycamore_turn==@froakie_second_turn
          need(@froakie_heals==2 && @r05_pre_potion_hp.between?(14,16) &&
               [23,24].include?(@froakie_second_max) && hp==@froakie_second_max,
               "Second Potion outcome left authorized scope")
          mark("froakie_second_native_heal",[@sycamore_turn,@r05_pre_potion_hp,hp,increase].join(","))
        end
        @r05_using_potion=false
      end
    end
  end

  def staged_move_stat(raw,stage)
    return nil unless raw.is_a?(Integer) && raw>0 && stage.is_a?(Integer) && stage.between?(-6,6)
    ratio=stage>=0 ? Rational(raw*(2+stage),2) : Rational(raw*2,2-stage)
    [ratio.floor,1].max
  end

  def squirtle_move_scores(scratch_power,ember_power,atk,spa,df,spd,blaze)
    return nil unless [scratch_power,ember_power,atk,spa,df,spd].all? { |x| x.is_a?(Integer) && x>0 }
    # Compare the pre-rounding attack term, not engine damage and never RNG.
    # Known battle: pure Fire user and pure Water defender. Fire STAB 3/2 and resistance 1/2.
    scores=[Rational(scratch_power*atk,df),Rational(3*ember_power*spa,4*spd)]
    scores[1]*=Rational(3,2) if blaze
    scores
  end

  def select_vs_squirtle(battle,moves,default)
    user=battle.battlers.first
    foe=battle.battlers[1]
    return default unless user.species==:FENNEKIN && foe.species==:SQUIRTLE
    indices=[:SCRATCH,:EMBER].map { |id| moves.index { |move| move && move.id==id } }
    stats=[user.attack,user.spatk,foe.defense,foe.spdef]
    stages=[user.stages[:ATTACK],user.stages[:SPECIAL_ATTACK],foe.stages[:DEFENSE],foe.stages[:SPECIAL_DEFENSE]]
    computed=stats.zip(stages).map { |stat,stage| staged_move_stat(stat,stage) }
    actual=indices.map { |i| i ? moves[i] : nil }
    powers=actual.map do |move|
      next nil unless move
      data=GameData::Move.try_get(move.id)
      move.respond_to?(:baseDamage) ? move.baseDamage : (data.respond_to?(:power) ? data.power : nil)
    end
    pp=actual.map { |move| move && move.pp }
    types=[user.pbTypes(true),foe.pbTypes(true)]
    weather=battle.field.weather
    blaze=user.hp*3<=user.totalhp && user.respond_to?(:hasActiveAbility?) && user.hasActiveAbility?(:BLAZE)
    scores=squirtle_move_scores(*powers,*computed,blaze)
    neutral_weather=[nil,:None,:NONE].include?(weather)
    classification=actual[0] && actual[1] &&
                   actual[0].respond_to?(:physicalMove?) && actual[0].physicalMove? &&
                   actual[1].respond_to?(:specialMove?) && actual[1].specialMove? &&
                   actual[0].type==:NORMAL && actual[1].type==:FIRE
    scope=types==[[:FIRE],[:WATER]] && neutral_weather && classification &&
          [:NONE,:None,nil].include?(user.status)
    # 7% margin keeps near ties and integer damage rounding on the proven move.
    favorable=scope && scores && pp.all? { |v| v && v>0 } && scores[1]*100>scores[0]*107
    selected=favorable ? indices[1] : default
    proof={:user_level=>user.level,:hp=>[user.hp,user.totalhp],:foe_hp=>[foe.hp,foe.totalhp],
           :stats=>stats,:stages=>stages,:effective=>computed,:available_pp=>pp,:base_powers=>powers,
           :types=>types,:weather=>weather,:status=>user.status,:verified_blaze=>!!blaze,
           :comparison_scope=>!!scope,:scores=>scores && scores.map { |v| [v.numerator,v.denominator] },
           :chosen=>moves[selected].id}
    mark("sycamore_squirtle_tactics_%02d" % @sycamore_turn,proof.inspect)
    selected
  rescue StandardError => e
    mark("sycamore_squirtle_stats_unavailable_%02d" % @sycamore_turn,e.class)
    default
  end

  def choose_froakie_move(battle,moves)
    user,foe=battle.battlers.first(2)
    need(user.species==:FROAKIE && user.pbTypes(true)==[:WATER] &&
         [:NONE,:None,nil].include?(user.status) &&
         [nil,:None,:NONE].include?(battle.field.weather),"Unexpected effective Froakie matchup")
    expected={BULBASAUR: [:GRASS,:POISON],CHARMANDER: [:FIRE],SQUIRTLE: [:WATER]}
    need(foe.pbTypes(true).sort==expected.fetch(foe.species).sort,"Unexpected live foe typing")
    order=[:POUND,:WATERGUN,:GROWL]
    indexes=order.map { |id| moves.index { |m| m && m.id==id && m.pp>0 } }
    scores=indexes.first(2).each_with_index.map do |i,k|
      next -1 unless i
      m=moves[i]
      base=m.respond_to?(:baseDamage) ? m.baseDamage : GameData::Move.get(m.id).power
      need([40,k==0 ? :NORMAL : :WATER]==[base,m.type] &&
           (k==0 ? m.physicalMove? : m.specialMove?),"Observed Froakie move power/category changed")
      attack=k==0 ? staged_move_stat(user.attack,user.stages[:ATTACK]) : staged_move_stat(user.spatk,user.stages[:SPECIAL_ATTACK])
      defense=k==0 ? staged_move_stat(foe.defense,foe.stages[:DEFENSE]) : staged_move_stat(foe.spdef,foe.stages[:SPECIAL_DEFENSE])
      modifier=k==0 ? 1 : (foe.species==:CHARMANDER ? 3 : Rational(3,4))
      modifier*=Rational(3,2) if k==1 && user.hp*3<=user.totalhp && user.hasActiveAbility?(:TORRENT)
      ((2*user.level/5+2)*base*attack/defense/50+2)*modifier
    end
    best=scores[0]>=scores[1] ? indexes[0] : indexes[1]
    need(best,"No eligible native Froakie damaging move")
    seed=user.effects[PBEffects::LeechSeed]
    need(seed.is_a?(Integer),"Unavailable native Leech Seed state")
    chosen=(foe.species==:BULBASAUR && @sycamore_turn==1 && indexes[2]) ? indexes[2] : best
    mark("froakie_sycamore_tactic_%02d" % @sycamore_turn,
         [foe.species,foe.hp,user.hp,seed,scores.map(&:to_s).join("|"),moves[chosen].id].join(","))
    chosen
  end

  def froakie_safety?
    BlueKalosNativeWalk::FROAKIE_DUEL && ENV["BLUE_KALOS_FROAKIE_SECOND_POTION"]=="1"
  end

  def bind_passive_hit(battle)
    return if @froakie_hits
    need(defined?(KalosPassiveNativeHit::Witness) &&
         battle.battlers.first(2).all? { |v| v.respond_to?(:pbProcessMoveHit,true) } &&
         [:pbCalcDamage,:pbInflictHPDamage].all? { |m| Battle::Move.instance_methods.include?(m) ||
                                                       Battle::Move.private_instance_methods.include?(m) },
         "Passive native hit API unavailable")
    @froakie_hits=KalosPassiveNativeHit::Witness.new(battle,lambda do |kind,payload|
      if kind==:hit
        @froakie_last_received=payload if payload[:target]==0
        fields=[:move,:source,:target,:source_species,:target_species,:source_hp,:target_hp_before,
                :target_hp_after,:calc_damage,:hp_loss,:critical,:type,:ability,:overgrow_ready]
        mark("froakie_passive_hit_%03d" % payload.fetch(:index),
             ([@sycamore_turn]+payload.values_at(*fields)+[payload.fetch(:stages).join("|")]).join(","))
      else
        mark("froakie_passive_unavailable",payload)
      end
    end)
    mark("froakie_passive_bound","5071,302")
  end

  def observe(t)
    @froakie_hits&.observe(t)
    r,m,b,call=t.self,t.method_id,t.binding,t.event==:call
    shop_ui_trace(t,r,m,b,call) if @potion_shop
    potion_receipts(t,r,m,b,call) if @potion_shop || @sycamore || m==:supply_shop
    if r.equal?(BlueKalosCamphrier) && m==:r05_blocked
      need(pos.first==5099 && !BlueKalosCamphrier.r05_open? &&
           BlueKalosPostViola.r04_open? && !BlueKalosCamphrier.r06_open?, "Unexpected earlier R05 gate")
      mark(call ? "r05_before_partner_closed" : "r05_closed_dialog_complete","5099")
    elsif r.equal?(BlueKalosPostViola) && m==:reception && !call && t.return_value==true
      need(pos.first==5071 && BlueKalosPostViola.r04_open?,"Wrong Lab reception")
      mark("sycamore_reception","5071,301")
    elsif r.equal?(BlueKalosOpening) && m==:aquacorde_heal && !call && t.return_value==true
      p=$player.party
      need(pos.first==5004 && BlueKalosPostViola.r04_open? && p.size==1 &&
           p.first.species==BlueKalosNativeWalk::EXPECTED_STARTER && p.first.hp==p.first.totalhp,"Authentic healing was not witnessed")
      mark("after_viola_field_heal","5004,102")
      if BlueKalosNativeWalk::FROAKIE_DUEL
        mon=p.first
        need($bag.quantity(:POTION)==0 && (6..7).cover?(mon.level) && mon.moves.any? { |v| v.id==:WATERGUN },
             "Froakie reached an unmodeled level or unexpected stock; stop before purchase")
        mark("froakie_post_viola_level",[mon.level,mon.exp,mon.hp,$player.money].join(","))
      end
    elsif r.equal?(BlueKalosPostViola) && m==:sycamore
      if call
        flags=BlueKalosOpening.flags
        need(pos.first==5071 && $player.party.size==1 && $bag.quantity(:POTION)==3 && BlueKalosPostViola.ready? &&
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
        if BlueKalosNativeWalk::FROAKIE_DUEL
          need($player.party.first.species==:FROAKIE && (6..7).cover?(highest) &&
               @sycamore_level==4 && BlueCampaign.active? && !BlueCampaign.master?,
               "Unmodeled native opponent floor; stop before battle")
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
        mark("sycamore_foe_hp_#{@sycamore_turn}",[foe.species,foe.hp,foe.totalhp].join(","))

        mon=$player.party.first
        if BlueKalosNativeWalk::FROAKIE_DUEL
          actor=battle.battlers.first
          seed=actor.effects[PBEffects::LeechSeed]
          need(seed.is_a?(Integer),"No trustworthy native Seed state")
          if froakie_safety?
            bind_passive_hit(battle)
            proven=mon.totalhp==24 && mon.hp.between?(14,16) && foe.hp.between?(9,11)
            r06_case=ENV["BLUE_MAPID_R06_WALK"]=="1" && [23,24].include?(mon.totalhp) &&
                     mon.hp.between?(14,16) && foe.hp.between?(9,12)
            if !@froakie_second_turn && (@froakie_heals||0)==1 && $bag.quantity(:POTION)==2 &&
               mon.species==:FROAKIE && (proven || r06_case) &&
               foe.species==:BULBASAUR && foe.totalhp==17 && seed==-1 &&
               foe.stages[:ATTACK]==-1 && [:NONE,:None,nil].include?(actor.status)
              need(@froakie_hits.count>0 && @froakie_hits.rejected==0,
                   "No trustworthy applied hits before the scoped Potion choice")
              @froakie_second_turn=@sycamore_turn
              @froakie_second_max=mon.totalhp
              mark("froakie_second_window_#{@sycamore_turn}",
                   [mon.hp,mon.totalhp,foe.hp,foe.totalhp,seed,$bag.quantity(:POTION)].join(","))
            end
          end
          if seed>=0
            need(!BlueKalosCamphrier.r05_open? && !BlueKalosCamphrier.r06_open?,
                 "Stop before any unearned gate opens")
            mark("sycamore_froakie_stop_seed",[foe.species,foe.hp,mon.hp,$bag.quantity(:POTION)].join(","))
          end
        end
        mark("sycamore_battle_turn_#{@sycamore_turn}",
             [mon.hp,mon.totalhp,$bag.quantity(:POTION),r.instance_variable_get(:@lastCmd).first].join(","))
      else
        mark("sycamore_battle_selected_#{@sycamore_turn}",t.return_value)
      end
    elsif @sycamore && r.is_a?(Battle::Scene) && m==:pbFightMenu
      @sycamore_fight=call
      if call
        battle=r.instance_variable_get(:@battle)
        moves=battle.battlers.first.moves
        priority=@sycamore_foe==:BULBASAUR ? [:EMBER,:SCRATCH,:TACKLE] : [:SCRATCH,:TACKLE,:EMBER]
        choice=priority.filter_map { |id| moves.index { |move| move.id==id && move.pp>0 } }.first
        if BlueKalosNativeWalk::FROAKIE_DUEL
          choice=choose_froakie_move(battle,moves)
        else
          need(choice,"No ordinary usable attacking move")
          choice=select_vs_squirtle(battle,moves,choice) if @sycamore_foe==:SQUIRTLE
        end
        mark("sycamore_battle_attack_#{@sycamore_turn}",choice)
        slots=moves.each_index.select { |idx| moves[idx] && moves[idx].id }
        need(slots.include?(choice) && (slots-[0,1,2,3]).empty?,"Active native move slot list invalid")
        mark("sycamore_fight_occupied_#{@sycamore_turn}",slots.join("|"))
        @sycamore_fight_cursor_last=nil
        mark("sycamore_legal_move_#{@sycamore_turn}",[moves[choice].id,@sycamore_foe].join(","))
      end
    elsif @sycamore && r.is_a?(Battle::Scene) && m==:pbUpdate && !call
      sprites=r.instance_variable_get(:@sprites)
      if @sycamore_command && (w=sprites["commandWindow"]) && w.visible
        mark("sycamore_battle_cursor_#{@sycamore_turn}_#{w.index}","visible")
      elsif @sycamore_fight && (w=sprites["fightWindow"]) && w.visible
        mark("sycamore_battle_move_#{@sycamore_turn}_#{w.index}","visible")
        now=Process.clock_gettime(Process::CLOCK_MONOTONIC)
        old=@sycamore_fight_cursor_last
        if !old || old[0]!=w.index || now-old[1]>=0.36
          @sycamore_fight_cursor_seq=(@sycamore_fight_cursor_seq||0)+1
          mark("sycamore_fight_cursor_%02d_%04d" % [@sycamore_turn,@sycamore_fight_cursor_seq],w.index)
          @sycamore_fight_cursor_last=[w.index,now]
        end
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
      if froakie_safety?
        terminal=@froakie_last_received
        complete=@froakie_hits && @froakie_hits.count>0 && @froakie_hits.rejected==0 &&
                 (r.decision==1 || (terminal && terminal[:target_species]==:FROAKIE &&
                                                terminal[:target_hp_after]==0))
        mark("froakie_passive_terminal",complete ? [r.decision,@froakie_hits.count,@froakie_second_turn||0].join(",") : "unattributed")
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
