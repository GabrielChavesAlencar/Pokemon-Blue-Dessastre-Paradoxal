# Real graphical Battle::Scene; only legally available move input and prompts.
module JohtoEcruteakTheaterSurfCheck
  module Picker
    def create_battle_scene
      scene=super
      q=JohtoEcruteakTheaterSurfCheck
      q.note_scene
      q.need(q.armed? && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
        scene.respond_to?(:pbForceEndSpeech,true),"Cena Rocket não nativa ou adiantada")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoEcruteakTheaterSurfCheck
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_count=0
      ally=battle.pbParty(0).compact
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
        [tr.trainer_type,tr.name,tr.version]==[TYPE,NAME,0] && tr.items.empty? &&
        @qa_foes.map { |p| [p.species,p.level] }==[[:KOFFING,12]] &&
        @qa_foes.all? { |p| !p.item_id && !p.moves.empty? && p.hp==p.totalhp } &&
        ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==
          [[:HAXORUS,100,:MOLDBREAKER,[:DRAGONCLAW,:CRUNCH]]] &&
        battle.decision==0 && !BlueJohtoEcruteak.progress.key?(RF) && q.quantity==0,"Elenco Rocket mudou")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoEcruteakTheaterSurfCheck
      q.phase("ECRUTEAK_THEATER_ROCKET_NATIVE_MOVES")
      i=@battle.battlers.fetch(idx).moves.each_index.find do |j|
        m=@battle.battlers.fetch(idx).moves[j]
        m && [:DRAGONCLAW,:CRUNCH].include?(m.id) && @battle.pbCanChooseMove?(idx,j,false)
      end
      q.need(idx==0 && @qa_count<3 && i && (yield i),"Motor recusou o golpe")
      @qa_count+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoEcruteakTheaterSurfCheck.need(text.include?("Will you switch your Pokémon?"),"Confirmação inesperada")
      false
    end
    def pbEndBattle(result)
      q=JohtoEcruteakTheaterSurfCheck
      q.phase("ECRUTEAK_THEATER_ROCKET_NATIVE_OUTCOME")
      q.need(!BlueJohtoEcruteak.progress.key?(RF) && q.quantity==0,"História adiantou vitória ou item")
      q.outcomes << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_count]
      super
    end
  end
end
