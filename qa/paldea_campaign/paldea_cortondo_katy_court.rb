# The visible Cortondo court remains gated by the physical Olive Roll result.
module PaldeaKatyCourt
  K=PaldeaCortondoKaty
  T=PaldeaCortondoTrial
  O=T::O
  ENTRY="Paldea: Cortondo battle escort [QA]".freeze
  EXIT="Paldea: return to Cortondo reception [QA]".freeze

  def self.owned?(id,event,label,xy)
    $game_map&.map_id==O::MAP && O::F.owner?($game_map,event,id,label) &&
      O.event_is_adjacent?($game_player,event) && O.pos($game_player)==xy
  end

  def self.enter?(id,event)
    return false unless owned?(id,event,ENTRY,[94,10])
    return true if O.passed?($PokemonGlobal)
    pbMessage("Recepção: Termine o Desafio da Azeitona antes de enfrentar a Katy.")
    false
  end

  def self.leave?(id,event)
    owned?(id,event,EXIT,[34,18])
  end

  def self.register
    flag="PaldeaCortondoKatyQA"
    if GameData::TrainerType.exists?(K::TRAINER)
      type=GameData::TrainerType.get(K::TRAINER)
      return type.real_name=="Líder de Ginásio" && type.flags.include?(flag)
    end
    return false unless pbResolveBitmap("Graphics/Trainers/#{K::TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_#{K::TRAINER}")
    GameData::TrainerType.register({id:K::TRAINER,real_name:"Líder de Ginásio",gender:1,
                                  base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match?(id,event)
    return false unless owned?(id,event,K::NAME,[36,18]) && register
    already=K.badge?($PokemonGlobal)
    result=K.challenge(**T.context(id,event).merge(player:$player,hero:$game_player,bag:$bag,
         battle:K.method(:native),heal:->(p) { p.heal_party },compatible:K.method(:tm_compatible?)))
    pbMessage("Katy: A Insígnia do Inseto é sua!") if !already && K.badge?($PokemonGlobal)
    case result
    when :tm_granted
      pbMessage("Katy: Leve a MT021, Pounce. Até a próxima!")
    when :tm_pending
      pbMessage("Katy: Sua insígnia está registrada. Volte quando tiver espaço na Bolsa para a MT021.")
    when :tm_unavailable
      pbMessage("Katy: A insígnia está registrada. A MT ainda não está disponível nesta versão.")
    when :lost_retry
      pbMessage("Katy: Vamos recuperar sua equipe. Você pode tentar de novo quando quiser.")
    end
    K.badge?($PokemonGlobal)
  end
end
