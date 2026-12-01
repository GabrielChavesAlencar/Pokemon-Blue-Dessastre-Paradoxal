# Stock graphical scene, deterministic input only; no HP/turn/result writes.
module JohtoEcruteakMortyCheck
  module Picker
    def create_battle_scene
      scene=super
      q=JohtoEcruteakMortyCheck
      q.note_scene
      q.need(q.armed? && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Cena gráfica não nativa ou iniciou cedo")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoEcruteakMortyCheck
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      ally=battle.pbParty(0).compact
      story=BlueJohtoEcruteak
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
        [tr.trainer_type,tr.name,tr.version]==[TYPE,NAME,0] && tr.items==ITEMS &&
        @qa_foes.map { |p| [p.species,p.level,p.item_id,p.moves.map(&:id)] }==TEAM &&
        @qa_foes.all? { |p| p.hp==p.totalhp } &&
        ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==[[:HAXORUS,100,:MOLDBREAKER,[:DRAGONCLAW]]] &&
        battle.decision==0 && !story.fog_earned? && !story.progress.key?(WIN),
        "Motor não iniciou o time e itens de Morty exatos")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoEcruteakMortyCheck
      q.phase("ECRUTEAK_MORTY_NATIVE_MOVES")
      i=@battle.battlers.fetch(idx).moves.index { |m| m && m.id==:DRAGONCLAW }
      q.need(idx==0 && @qa_inputs<9 && i && (yield i),"Motor recusou ataque real")
      @qa_inputs+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoEcruteakMortyCheck.need(text.include?("Will you switch your Pokémon?"),"Confirmação inesperada")
      false
    end
    def pbEndBattle(result)
      q=JohtoEcruteakMortyCheck
      q.phase("ECRUTEAK_MORTY_NATIVE_OUTCOME")
      q.need(!BlueJohtoEcruteak.fog_earned? && !BlueJohtoEcruteak.progress.key?(WIN) &&
        q.messages.empty?,"Roteiro escreveu Fog antes do motor")
      q.outcomes << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_inputs]
      super
    end
  end
end
