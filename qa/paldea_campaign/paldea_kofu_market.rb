# Map-local adaptation of Kofu's wallet errand, Hugo's battle and the story auction.
module PaldeaKofuMarket
  Q=PaldeaKofuTest
  WALLET=:PALDEA_KOFU_WALLET
  TYPE=:PALDEA_QA_HUGO
  STANCES={desk:[33,42],guard:[29,40],kofu:[31,40],auction:[33,40]}.freeze
  PARTY=[
    [:FLOATZEL,28,[:WATERGUN,:BITE,:SWIFT,:AQUAJET].freeze].freeze,
    [:CLAUNCHER,28,[:FLAIL,:AQUAJET,:SMACKDOWN,:HONECLAWS].freeze].freeze
  ].freeze

  def self.item
    slot=GameData::Item.get(:BICYCLE).pocket
    existing=GameData::Item.try_get(WALLET)
    if existing
      return existing.is_key_item? && existing.pocket==slot && existing.has_flag?("PaldeaKofuWallet")
    end
    GameData::Item.register({id:WALLET,real_name:"Carteira de Kofu",real_name_plural:"Carteiras de Kofu",
      real_description:"Kofu esqueceu esta carteira antes de partir para Porto Marinada.",
      pocket:slot,price:0,sell_price:0,consumable:false,flags:["KeyItem","PaldeaKofuWallet"]})
    true
  end

  def self.hugo
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    type=GameData::TrainerType.try_get(TYPE)
    if type
      return nil unless type.flags.include?("PaldeaKofuHugoQA")
    else
      return nil unless pbResolveBitmap("Graphics/Trainers/#{TYPE}") && pbResolveBitmap("Graphics/Characters/trainer_#{TYPE}")
      GameData::TrainerType.register({id:TYPE,real_name:"Treinador de Ginásio",gender:0,
                                     base_money:140,skill_level:70,flags:["PaldeaKofuHugoQA"]})
    end
    party=PARTY.map do |species,level,moves|
      return nil unless GameData::Species.exists?(species) && moves.all? { |move| GameData::Move.exists?(move) }
      {species:species,level:level,moves:moves.dup,gender:0,no_tera:true}
    end
    trainer=GameData::Trainer.new({id:[TYPE,"Hugo",0],trainer_type:TYPE,real_name:"Hugo",
                                  version:0,items:[],pokemon:party}).to_trainer
    before=$player.money
    begin
      %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      answer=TrainerBattle.start_core(trainer)
      $player.money=before+3920 if answer==1
      answer
    ensure
      $game_temp.clear_battle_rules
    end
  end

  def self.choose(game,options)
    return nil if options.empty?
    info=game[:price]==0 ? "A primeira oferta pela wakame é de 10.000." : "Maior oferta atual: #{game[:price]}."
    pbMessage(info,options.map { |n| "Oferecer #{n}" }+["Sair do leilão"],options.length+1)
  end

  def self.run(id,event,phase)
    spec=Q::MAPS[phase]
    return unless spec && Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==spec[0] &&
                Q::F.owner?($game_map,event,id,spec[1]) && [$game_player.x,$game_player.y]==STANCES[phase] && item
    initial=Q.state($PokemonGlobal)&.fetch(:stage)
    bag_before=Marshal.load(Marshal.dump($bag.pockets))
    state_before=Q::A.current_state($PokemonGlobal)
    coins=$player.money
    case phase
    when :desk
      if initial.nil?
        unless $bag.quantity(WALLET)==0 && $bag.can_add?(WALLET,1) && $bag.add_all(WALLET,1) &&
               $bag.quantity(WALLET)==1
          $bag.pockets.replace(bag_before)
          pbMessage("Recepção: Abra espaço na Bolsa para a carteira do Kofu.")
          return
        end
      end
    when :guard
      return if initial==:carrying_wallet && $bag.quantity(WALLET)!=1
    when :kofu
      if initial==:guard_defeated
        unless $bag.quantity(WALLET)==1 && $bag.remove(WALLET,1) && $bag.quantity(WALLET)==0
          $bag.pockets.replace(bag_before)
          return
        end
      end
    end
    result=Q.do_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step:phase,battle:method(:hugo),
                     choose:method(:choose),reset:-> { $player.heal_party })
    if phase==:desk && initial.nil? && result!=:carrying_wallet ||
       phase==:kofu && initial==:guard_defeated && result!=:auction_ready
      $bag.pockets.replace(bag_before)
    end
    $player.money=coins if phase==:guard && initial==:carrying_wallet && result!=:guard_defeated && $player.money!=coins
    case result
    when :carrying_wallet
      pbMessage("Recepção: Kofu saiu correndo para Porto Marinada e deixou a carteira cair. Leve-a ao mercado, por favor.")
    when :guard_defeated
      pbMessage("Hugo: Você venceu. Pode entregar a carteira ao Kofu.")
    when :lost_retry
      pbMessage("Hugo: Recupere sua equipe e volte quando quiser tentar de novo.")
    when :auction_ready
      pbMessage("Kofu: Obrigado pela carteira! Use 50.000 do meu dinheiro para comprar wakame de Hoenn no leilão.")
    when :auction_won
      paid=Q.state($PokemonGlobal).fetch(:paid)
      begin
        $player.money=coins+Q::BUDGET-paid
      rescue StandardError
        $player.money=coins
        $PokemonGlobal.instance_variable_set(Q::A::STORE,state_before)
        raise
      end
      pbMessage("Kofu: Arrematou a wakame por #{paid}! Pode ficar com o troco. Nos vemos no ginásio.")
    when :already_done
      pbMessage("A prova de Porto Marinada já está concluída.") if initial==:auction_won
    end
    result
  end
end
