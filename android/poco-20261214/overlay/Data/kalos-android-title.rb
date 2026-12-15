BlueKantoTitle.send(:remove_const, :START_REGIONS)
module BlueKantoTitle
  START_REGIONS = [
    ["Decades", :decades],
    ["Kanto", :kanto],
    ["Johto (piloto experimental)", :johto],
    ["Hoenn (piloto experimental)", :hoenn],
    ["Sinnoh (instalação necessária)", :sinnoh],
    ["Unova (inicio BW1)", :unova],
    ["Kalos (indisponível)", :kalos],
    ["Alola (previa de Melemele)", :alola_preview],
    ["Galar (previa para explorar)", :galar_preview],
    ["Paldea (indisponível)", :unavailable],
    ["Hisui (indisponível)", :unavailable],
    ["Voltar ao menu", :cancel]
  ].freeze
  def self.mapid_new_game_ready?(region)
    return false unless mapid_lab_title? && [:johto, :hoenn, :sinnoh, :kalos, :unova].include?(region)
    return false unless defined?(BlueMapIDLabRegionalStart) &&
      BlueMapIDLabRegionalStart.respond_to?(:available?) &&
      BlueMapIDLabRegionalStart.respond_to?(:request_initial)
    BlueMapIDLabRegionalStart.available?(region.to_s.upcase) == true
  rescue StandardError
    false
  end
  def self.mapid_request_new_game(region)
    return false unless mapid_new_game_ready?(region)
    BlueMapIDLabRegionalStart.request_initial(region.to_s.upcase) == true
  rescue StandardError
    false
  end
  def self.start_region_names
    kanto = defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:kanto_integrated?) &&
            BlueRegionStart.kanto_integrated?
    hoenn = defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:hoenn_integrated?) &&
            BlueRegionStart.hoenn_integrated?
    johto = defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:johto_spawn) &&
            BlueRegionStart.johto_spawn
    johto_release = johto && BlueRegionStart.respond_to?(:johto_install_proof) &&
                    BlueRegionStart.johto_install_proof
    sinnoh = defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:sinnoh_spawn) && BlueRegionStart.sinnoh_spawn
    START_REGIONS.map do |name, region|
      if (MAPID_ANDROID_SINGLE_NEW_GAME || mapid_lab_title?) && [:johto, :hoenn, :sinnoh, :kalos, :unova].include?(region)
        title = {johto: "Johto", hoenn: "Hoenn", sinnoh: "Sinnoh", kalos: "Kalos", unova: "Unova (inicio BW1)"}.fetch(region)
        next _INTL(mapid_new_game_ready?(region) ? title : title + " (início direto em preparação)")
      end
      label = if region == :johto && johto
                # Same main game and shared save as Kanto/Hoenn.
                "Johto"
              elsif region == :johto
                "Johto (instalação necessária)"
              elsif region == :kanto && !kanto
                "Kanto (instalação necessária)"
              elsif region == :hoenn && hoenn
                "Hoenn"
              elsif region == :sinnoh && sinnoh
                "Sinnoh"
              else
                name
              end
      _INTL(label)
    end
  end
  def self.choose_start_region
    loop do
      choice = BlueKalosAndroidExplicitPicker.pick(start_region_names, START_REGIONS.index { |_, region| region == :kalos } || 0)
      return :cancel unless choice.is_a?(Integer) && (0...START_REGIONS.length).cover?(choice)
      region = START_REGIONS[choice][1]
      if (MAPID_ANDROID_SINGLE_NEW_GAME || mapid_lab_title?) && [:johto, :hoenn, :sinnoh, :kalos, :unova].include?(region)
        return :integrated if mapid_request_new_game(region)
        pbMessage(_INTL("O prólogo desta região e a escolha do inicial no mapa ainda não estão disponíveis. " +
                        "A seleção não abriu nem alterou um save."))
        next
      end
      case region
      when :alola_preview
        return :integrated if BlueAlolaSharedAndroid.request!
        pbMessage("Previa de Alola indisponivel. Nenhum save foi alterado.")
      when :galar_preview
        if BlueGalarAndroidPreview.request!
          return :integrated
        end
        pbMessage("Previa de Galar indisponivel. Nenhum save foi alterado.")
      when :decades
        # Prevent a second region picker in the old Decades Story Mode event.
        BlueRegionStart.request_initial("DECADES") if defined?(BlueRegionStart) &&
                                                     BlueRegionStart.respond_to?(:request_initial)
        return :decades
      when :kanto
        # Kanto runs in the same Game.exe and save system as Decades only when
        # an audited map+PBS installation exists in the MAIN game directory.
        if defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:request_initial) &&
           BlueRegionStart.request_initial("KANTO")
          return :integrated
        end
        pbMessage(_INTL("Kanto não foi instalado. Feche o jogo e abra novamente o Blue-Story.exe: ele tentará baixar e integrar Kanto automaticamente. Se a instalação falhar, consulte o diagnóstico em .blue-work/kanto-install-status.json. Seus saves serão preservados."))
      when :johto
        # Installable Johto belongs to the SAME Game.exe, save and regional
        # journey as Kanto/Hoenn. A separate experimental QA launcher is only
        # a fallback while the shared installer lacks a verified start point.
        if defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:request_initial) &&
           BlueRegionStart.request_initial("JOHTO")
          return :integrated
        end
        # The main New Game picker must NEVER launch another executable or
        # switch to a standalone Johto save. Experimental pilots are only
        # available through the separate "Testar Johto" title command.
        pbMessage(_INTL("Johto ainda não foi instalada no jogo principal. Feche o jogo e abra Blue-Story.exe. Coloque o arquivo Johto_Offline_Fase12_Auditoria_Integracao_Privado.zip em Downloads, sem extrair. Veja o erro exato em .blue-work/johto-main-install-status.json. Decades, Kanto e Hoenn permanecem disponíveis."))
      when :hoenn
        if defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:hoenn_integrated?) &&
           BlueRegionStart.hoenn_integrated? &&
           BlueRegionStart.respond_to?(:request_initial) &&
           BlueRegionStart.request_initial("HOENN")
          return :integrated
        end
        # Keep existing isolated pilot available until the shared 199-map
        # installation is verified. It retains its own independent save.
        return :launched if launch_hoenn
        pbMessage(_INTL("Hoenn ainda não está integrada nesta instalação. Coloque o ZIP original de Hoenn na pasta do projeto e execute a atualização Blue-Story.exe. Seus saves de Decades/Kanto não foram modificados."))
      when :sinnoh
        if defined?(BlueRegionStart) && BlueRegionStart.respond_to?(:sinnoh_spawn) &&
           BlueRegionStart.sinnoh_spawn && BlueRegionStart.request_initial("SINNOH")
          return :integrated
        end
        pbMessage(_INTL("Para instalar Sinnoh neste jogo, coloque os dois ZIPs de origem junto ao Blue-Story.exe e abra o inicializador novamente."))
      when :cancel then return :cancel
      when :unavailable
        pbMessage(_INTL("Essa região ainda não tem uma campanha jogável instalada. Nenhum save foi alterado."))
      else
        # Other regions still require separate experimental copies. They must
        # never silently start Decades or claim to share its progress.
        return :launched if public_send("launch_#{region}")
      end
    end
  end
end

# JoiPlay title input can be wrapped by more than one native UI plugin.
# Observe the existing chooser, then provide the same regional dialog only
# if its native menu selection escaped that wrapper. Continue never enters it.
module BlueKalosAndroidChoiceWitness
  def choose_start_region(*args)
    BlueKalosAndroidChoiceFence.called!
    deadline = System.uptime + 1.5
    while Input.press?(Input::USE) && System.uptime < deadline
      Graphics.update
      Input.update
    end
    Input.update
    choice = super
    File.binwrite("Data/kalos-android-last-choice.txt",choice.to_s)
    choice
  end
end
module BlueKalosAndroidChoiceFence
  def self.called!
    @calls = (@calls || 0)+1
  end
  def self.calls
    @calls || 0
  end
  def pbChoose(commands, *args)
    loop do
      baseline = BlueKalosAndroidChoiceFence.calls
      index = super(commands,*args)
      is_new = commands.is_a?(Array) && index.is_a?(Integer) &&
        index >= 0 && commands[index] == _INTL("New Game")
      return index unless is_new && BlueKalosAndroidBoot.owned? &&
        baseline == BlueKalosAndroidChoiceFence.calls
      picked = BlueKantoTitle.choose_start_region
      return index if [:decades,:integrated].include?(picked)
      quit = commands.index(_INTL("Quit Game"))
      return quit if picked == :launched && quit
    end
  end
end
BlueKantoTitle.singleton_class.prepend(BlueKalosAndroidChoiceWitness)
PokemonLoad_Scene.prepend(BlueKalosAndroidChoiceFence)
module BlueKalosAndroidExplicitPicker
  def self.pick(names, first)
    return -1 unless BlueKalosAndroidBoot.owned? && names.is_a?(Array) && names.size > 1
    win = Window_CommandPokemonEx.new(names)
    win.z = 99999
    win.resizeToFit(win.commands)
    win.height = [win.height, Graphics.height - 12].min
    win.x = [Graphics.width - win.width - 6, 0].max
    win.y = 6
    win.index = first
    win.visible = true
    armed = false
    earliest = System.uptime + 0.45
    File.binwrite("Data/kalos-qa-picker-16.txt", "shown\n")
    loop do
      Graphics.update
      Input.update
      win.update
      unless armed
        armed = System.uptime >= earliest && !Input.press?(Input::USE) && !Input.press?(Input::BACK)
        next
      end
      return -1 if Input.trigger?(Input::BACK)
      if Input.trigger?(Input::USE)
        File.binwrite("Data/kalos-qa-picker-16.txt", "picked=#{win.index}\n")
        return win.index
      end
    end
  ensure
    win.dispose if win && !win.disposed?
    Input.update
  end
end
