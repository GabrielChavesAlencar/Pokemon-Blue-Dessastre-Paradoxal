# Isolated Android QA candidate. Deliberately not loaded by default.
module BluePaldeaCityReceptionAudioQA
  QA_ROOT="/storage/emulated/0/Download/BlueMapID-Paldea-OFFLINE-QA-westroad00a1".freeze
  K=[:map_id,:event_id,:label,:origin,:arrival].freeze
  ROWS=[
    [8005,1,"Paldea: Levincia gym door [QA]",[49,52],[114,20],"Blue_Paldea_Levincia.ogg","Blue_Paldea_Gym_Lobby.ogg"],
    [8005,2,"Paldea: Exit Levincia reception [QA]",[114,21],[49,53],"Blue_Paldea_Gym_Lobby.ogg","Blue_Paldea_Levincia.ogg"],
    [8010,1,"Paldea: Alfornada gym reception door [QA]",[44,25],[94,20],"Blue_Paldea_Alfornada.ogg","Blue_Paldea_Gym_Lobby.ogg"],
    [8010,2,"Paldea: Exit Alfornada reception [QA]",[94,21],[44,26],"Blue_Paldea_Gym_Lobby.ogg","Blue_Paldea_Alfornada.ogg"],
    [8011,1,"Paldea: Montenevera gym door [QA]",[20,24],[77,20],"Blue_Paldea_Montenevera.ogg","Blue_Paldea_Gym_Lobby.ogg"],
    [8011,2,"Paldea: Return to Montenevera stage [QA]",[77,21],[20,25],"Blue_Paldea_Gym_Lobby.ogg","Blue_Paldea_Montenevera.ogg"]
  ].map{|row|row.each{|field|field.freeze}.freeze}.freeze
  PINS={
    "Data/blue-paldea-campaign-android/Map8005.rxdata"=>"8ad8b7a2887be83b32427438e86c86d9a4a8f75f5dd8b746f35134787a0f9201",
    "Data/blue-paldea-campaign-android/Map8010.rxdata"=>"e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef",
    "Data/blue-paldea-campaign-android/Map8011.rxdata"=>"d3a122b62c8cc9bfecdf35ea3f56183117d63f87647c103cc0df3a6612ce3f22",
    "Audio/BGM/Blue_Paldea_Levincia.ogg"=>"d26071d5e419fdaf8b4ad00ac5780afa5bc38c3ac592fa23108ff0abe3d63729",
    "Audio/BGM/Blue_Paldea_Alfornada.ogg"=>"b80e6c96e708283958de1c5596f0fb884c8863fee5b00b6368a6e228a55ccf6c",
    "Audio/BGM/Blue_Paldea_Montenevera.ogg"=>"09037a62b985230e958c0640ec06790e11b3a46aa218beb7bf424740e7ebae70",
    "Audio/BGM/Blue_Paldea_Gym_Lobby.ogg"=>"286cb0cbf599b10278d6ec42c4051e6b2a9f056162c21159cd2c0db2b13ee3b1"
  }.freeze
  def self.normalized(cue)
    cue.to_s.sub(/\.ogg\z/i,"")
  end
  def self.pick(row,before,after,owned,completed,battle)
    return nil unless owned==true && completed==true && battle==false && ROWS.include?(row)
    a=normalized(before)
    b=normalized(after)
    return nil unless a==b && (a.empty? || a==normalized(row[5]))
    row[6]
  end
  def self.owned?(map_id)
    @owned && @owned.call(map_id)==true
  end
  def self.track
    val=$game_system && $game_system.getPlayingBGM
    val && val.name
  end
  def self.destination(temp)
    [temp.player_new_map_id,temp.player_new_x,temp.player_new_y]
  end
  def self.capture(id,actor,params)
    return nil unless $game_temp && !$game_temp.player_transferring &&
      !$game_temp.in_battle && $game_map && params.is_a?(Array) && params[0]==0
    map_id=$game_map.map_id
    return nil unless params[1]==map_id && owned?(map_id) && actor.is_a?(Game_Event) &&
      actor.id==id && actor.trigger==0 && !actor.instance_variable_get(:@erased)
    original=actor.instance_variable_get(:@event)
    return nil unless original.is_a?(RPG::Event) && original.id==id
    edge=[map_id,id,original.name,[original.x,original.y],params[2,2]]
    return nil unless [actor.x,actor.y]==edge[3]
    ROWS.find{|row|row[0,5]==edge}
  rescue StandardError
    nil
  end
  def self.arm(temp,row)
    return unless temp && row && temp.player_transferring && destination(temp)==[row[0],*row[4]]
    temp.instance_variable_set(:@blue_paldea_qa_city_cue,row)
  rescue StandardError
    nil
  end
  def self.take(temp)
    row=temp && temp.instance_variable_get(:@blue_paldea_qa_city_cue)
    return nil unless row
    temp.remove_instance_variable(:@blue_paldea_qa_city_cue)
    return nil unless temp.player_transferring && destination(temp)==[row[0],*row[4]]
    [row,track]
  rescue StandardError
    nil
  end
  def self.commit(token)
    return unless token && $game_map && $game_player && $game_temp && $game_system
    row,before=*token
    return unless $game_map.map_id==row[0] && [$game_player.x,$game_player.y]==row[4] &&
      !$game_temp.player_transferring
    cue=pick(row,before,track,owned?(row[0]),true,$game_temp.in_battle==true)
    return unless cue
    $game_system.bgm_play(RPG::AudioFile.new(cue,80,100))
  rescue StandardError
    nil
  end
  module NativeSchedule
    def command_201(*args,**kwargs,&block)
      row=nil
      begin
        row=BluePaldeaCityReceptionAudioQA.capture(@event_id,get_character(0),@parameters)
      rescue StandardError
      end
      answer=super
      BluePaldeaCityReceptionAudioQA.arm($game_temp,row)
      answer
    end
  end
  module NativeArrival
    def transfer_player(*args,**kwargs,&block)
      token=BluePaldeaCityReceptionAudioQA.take($game_temp)
      answer=super
      BluePaldeaCityReceptionAudioQA.commit(token)
      answer
    end
  end
  def self.install!(crypto,owned)
    return false unless File.realpath(Dir.pwd)==QA_ROOT && owned.respond_to?(:call) &&
      defined?(Interpreter) && Interpreter.method_defined?(:command_201) &&
      defined?(Scene_Map) && Scene_Map.method_defined?(:transfer_player)
    valid=PINS.all? do |file,pin|
      next false unless File.file?(file) && !File.symlink?(file) && (4..32_000_000).cover?(File.size(file))
      crypto.sha256(File.binread(file))==pin
    end
    return false unless valid
    @owned=owned
    Interpreter.prepend(NativeSchedule) unless Interpreter.ancestors.include?(NativeSchedule)
    Scene_Map.prepend(NativeArrival) unless Scene_Map.ancestors.include?(NativeArrival)
    true
  rescue StandardError
    false
  end
end
