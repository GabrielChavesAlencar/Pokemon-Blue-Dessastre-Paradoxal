# encoding: UTF-8
# Inactive native 2D story scenes with original narrative summarized/rephrased.
# Special scenes require real, independently bound drivers. No fake teleport,
# relic grant, capture or title; if a driver is absent the sequence holds.
require_relative "MapIDGalarFinale"
module MapIDGalarFinale
  class NativeSceneRunner
    TEXT={
      "arrive_wyndon"=>["Wyndon! Aqui acontece a Copa dos Campeões de Galar."],
      "register_cup"=>["Recepção: Oito insígnias conferidas. Você está inscrito na Copa dos Campeões."],
      "semis_ready"=>["Recepção: Prepare sua equipe. A primeira adversária é Marnie; a segunda vaga será disputada com Hop."],
      "dinner_missing_leon"=>["Hop: O Leon ainda não chegou ao jantar. Ele estava em reunião com Rose. Vamos procurá-lo."],
      "eric_chase1"=>["Piers: O funcionário da Macro Cosmos levou a chave do monotrilho. Encontre-o entre as pessoas na praça."],
      "eric_chase2"=>["Eric: Ainda não vou entregar a chave!","Piers: Ele mudou de esconderijo. Procure-o novamente."],
      "eric_chase3"=>["Eric: Última tentativa! Depois disso, não vou conseguir fugir de vocês."],
      "key_and_piers"=>["Piers: Agora vamos recuperar a chave. O monotrilho para a torre precisa estar liberado na estação."],
      "ride_to_tower"=>["O monotrilho parte rumo à Rose Tower."],
      "rose_leon"=>["Rose: O futuro energético de Galar me preocupa. A crise pode acontecer em muitos anos.","Leon: A segurança de Galar importa, mas a competição não deve ser interrompida hoje.","Hop: Vamos voltar ao hotel. Amanhã são as finais."],
      "finals_ready"=>["Recepção: A chave das finais está pronta. Depois do imprevisto de Bede, seus confrontos serão Nessa, o líder de Stow e Raihan."],
      "hop_encourages"=>["Hop: Foi uma Copa incrível. Torcerei por você na final, mesmo sendo contra o meu irmão."],
      "darkest_day_broadcast"=>["Rose aparece no telão e anuncia a ativação da Noite Sombria.","O duelo final contra Leon foi interrompido. O distrito de Hammerlocke precisa de ajuda."],
      "meet_hop_return"=>["Hop: No coração da floresta vimos as formas dos antigos heróis. Vamos procurar a espada e o escudo."],
      "retrieve_both_relics"=>["Sonia: Os objetos históricos estão ligados aos dois Pokémon lendários."],
      "oleana_requests_help"=>["Oleana: Rose despertou Eternatus. Precisamos parar a energia fora de controle antes que ela destrua Galar."],
      "leon_cannot_capture"=>["Leon: Não consegui capturá-lo. Precisamos enfrentar Eternatus juntos!"],
      "recovery_three_days"=>["Após o fim da Noite Sombria, a região se recupera. Três dias depois, a final da Copa pode enfim acontecer."],
      "champion_ready"=>["Recepção: Prepare-se. A última batalha da Copa será contra Leon, o campeão."],
      "mom_postgame"=>["Mãe: Parabéns por se tornar campeão! Hop foi à floresta; talvez queira conversar com ele."],
      "return_artifacts"=>["Sonia: Vamos devolver os artefatos ao lugar de repouso.","Dois homens se apresentam como descendentes dos antigos reis. Eles roubam os artefatos e desafiam vocês."],
      "sonia_scans"=>["Sonia: Meu detector registrou um enorme pico de partículas perto de Turffield. Há risco no estádio."],
      "assistant_wishing_stars"=>["A assistente de Sonia confessa que ajudava os irmãos a obter as Estrelas dos Desejos.","Os estádios de Stow-on-Side, Ballonlea, Circhester e Hammerlocke estão em alerta."],
      "yamper_unlock"=>["Sonia: Usaram a energia da usina para provocar os lendários. Yamper, ajude a abrir o acesso ao elevador!"],
      "hero_rescues_hop"=>["O lendário enfurecido avança. O outro aparece e protege Hop; a calma começa a retornar.","Hop acompanha o primeiro para ajudá-lo. O herói restante está pronto para seu desafio."],
      "brothers_atone"=>["Sordward e Shielbert reconhecem o dano que causaram e prometem reparar suas ações. O telefone toca: Hop pede ajuda na floresta."],
      "hop_catches_opposite"=>["Hop: Consegui conquistar a confiança do lendário. Ele veio comigo por vontade própria! Que tal uma última batalha?"],
      "hop_professor_apology"=>["Hop: Quero estudar os Pokémon e ser pesquisador. Vou continuar sendo seu rival!","Sonia: Você será meu assistente na pesquisa. Vamos descobrir novas histórias juntos."],
      "battle_tower_reopen"=>["Leon reorganizou a antiga Rose Tower como Battle Tower. Os desafios pós-campeonato não são a Copa principal."]
    }.freeze
    # Scene-specific drivers return true only after visible scripted motion,
    # actual transfer, item changes, contact or earned phase. The plain lines
    # above cannot satisfy these scenes by themselves.
    SPECIAL={
      "arrive_wyndon"=>[:arrival_role,:wyndon_city],
      "ride_to_tower"=>[:arrival_role,:rose_reception],
      "retrieve_both_relics"=>[:relics,%w[RUSTEDSWORD RUSTEDSHIELD]],
      "dinner_missing_leon"=>[:meeting,:hotel],
      "eric_chase1"=>[:visible_actor,:eric_chase1],
      "eric_chase2"=>[:visible_actor,:eric_chase2],
      "eric_chase3"=>[:visible_actor,:eric_chase3],
      "key_and_piers"=>[:monorail_key,:recovered],
      "rose_leon"=>[:meeting,:rose_leon],
      "darkest_day_broadcast"=>[:broadcast,:darkest_day],
      "meet_hop_return"=>[:meeting,:hop_postwick],
      "recovery_three_days"=>[:recovery,:completed],
      "return_artifacts"=>[:artifacts,:returned_and_stolen],
      "assistant_wishing_stars"=>[:assistant_reveal,:completed],
      "yamper_unlock"=>[:elevator_unlock,:completed],
      "hero_rescues_hop"=>[:rescue,:completed],
      "hop_catches_opposite"=>[:npc_hero_capture,:completed],
      "battle_tower_reopen"=>[:tower_phase,:battle_tower]
    }.freeze
    def initialize(drivers:{})
      @drivers=drivers
    end
    def call(key,role,data,token,host)
      id=data["id"]; lines=TEXT[id]
      return nil unless lines && host.region_key=="GALAR"
      # A missing special driver is openly deferred, never a dialog-only gate.
      return nil if SPECIAL.key?(id) && !@drivers[id].respond_to?(:call)
      lines.each{|line|pbMessage(line)}
      witness={}
      if SPECIAL.key?(id)
        witness=@drivers[id].call(key,role,host)
        field,expected=SPECIAL[id]
        return nil unless witness.is_a?(Hash) && witness[field]==expected
      end
      # For ordinary native dialogue, returning means the actual visible UI
      # sequence closed. Driver receipts for special scenes are stricter.
      {kind: :scene,action:key,role:role,owner:host.owner_id,token:token,native:true,
        result: :completed,scene_key:id,completed_scene:true}.merge(SPECIAL.key?(id) ? {SPECIAL[id][0]=>witness[SPECIAL[id][0]]} : {}).merge(id=="retrieve_both_relics" ? {relic_grants:witness[:relic_grants]} : {})
    end
  end

  # Actual Pokémon reward, never treat gift as a capture event. Distinct from
  # item gifts and scripted hero captures. Party/Box proof is mandatory.
  class NativePokemonGiftRunner
    GIFTS={"CHARMANDER"=>[5,true],"TYPENULL"=>[50,false]}.freeze
    def call(key,role,data,token,host)
      id=data["id"]; lv,gmax=GIFTS[id]
      return nil unless lv && GameData::Species.exists?(id.to_sym) && host.capture_space?
      before=host.owned_snapshot;return nil unless before
      pk=Pokemon.new(id.to_sym,lv)
      pk.gmax_factor=true if gmax && pk.respond_to?(:gmax_factor=)
      identity="#{host.owner_id}:#{pk.personalID}"
      return nil unless pbAddPokemon(pk)
      after=host.owned_snapshot; return nil unless after && !before.key?(identity) && after[identity] &&
        after[identity][:species]==id && after[identity][:owner]==host.owner_id
      {kind: :gift,action:key,role:role,owner:host.owner_id,token:token,native:true,result: :received,
       gift_key:id,granted_delta:1,individual:identity}
    end
  end
end
