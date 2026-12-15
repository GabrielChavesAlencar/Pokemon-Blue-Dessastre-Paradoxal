# frozen_string_literal: true
require_relative "campaign"

module Hisui
  # Build the Catalog tracks input from authorized local files only.
  # Does not copy, download or expose path names in diagnostics.
  module AudioIntake
    EXT = %w[ogg wav mp3].freeze
    NAME = /\A[A-Za-z0-9_][A-Za-z0-9_ -]*\.(?:ogg|wav|mp3)\z/
    SHA = /\A[0-9a-f]{64}\z/

    def self.resolve(reference:, records:, game_root:, authorization:)
      accepted = {}
      rejected = {}
      root = File.realpath(game_root)
      folder = File.realpath(File.join(root, "Audio", "BGM", "Hisui"))
      return {tracks: {}, rejected: {"package" => :outside_hisui}} unless folder == File.join(root, "Audio", "BGM", "Hisui")
      seen = {}
      records.each do |key, row|
        track = reference.fetch("tracks")[key]
        unless track && row.is_a?(Hash) && row["basis"].to_s.strip != "" &&
               row["sha256"].to_s.match?(SHA) && row["file"].to_s.match?(NAME) &&
               row.values_at("release", "disc", "index") == track.values_at("release", "disc", "index")
          rejected[key] = :unknown_or_invalid
          next
        end
        unless authorization.call(key, row.fetch("basis"), row.fetch("sha256")) == true
          rejected[key] = :not_authorized
          next
        end
        path = File.join(folder, row.fetch("file"))
        audio_name = File.basename(path, ".*")
        # Blue resolves stems. Two different extensions with one stem are ambiguous.
        aliases = Dir.children(folder).select { |name| File.basename(name, ".*").casecmp?(audio_name) }
        unless aliases == [row["file"]] && !seen[audio_name.downcase] && File.file?(path) &&
               File.realpath(path) == path && Digest::SHA256.file(path).hexdigest == row["sha256"]
          rejected[key] = :file_mismatch
          next
        end
        seen[audio_name.downcase] = true
        accepted[key] = {"path" => path, "audio_name" => "Hisui/#{audio_name}",
                         "sha256" => row["sha256"], "licensed" => true}.freeze
      rescue SystemCallError
        rejected[key] = :file_not_readable
      end
      {tracks: accepted.freeze, rejected: rejected.freeze}
    rescue SystemCallError
      {tracks: {}, rejected: {"package" => :missing_local_folder}}
    end
  end
end
