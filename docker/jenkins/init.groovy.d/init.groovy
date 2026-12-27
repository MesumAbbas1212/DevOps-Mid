import jenkins.model.*
import hudson.model.*
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import hudson.plugins.git.*
import com.cloudbees.jenkins.GitHubPushTrigger

def instance = Jenkins.getInstanceOrNull()
if (instance == null) {
    return
}

instance.setNumExecutors(2)

def jobName = "fa23-bse-048-final-pipeline"

if (instance.getItem(jobName) == null) {
    def job = instance.createProject(WorkflowJob, jobName)
    def scm = new GitSCM(
        [new UserRemoteConfig("https://github.com/MesumAbbas1212/DevOps-Mid.git", null, null, "origin")],
        [new BranchSpec("*/main")],
        false, [], null, null, [])
    def defn = new CpsScmFlowDefinition(scm, "Jenkinsfile")
    defn.setLightweight(true)
    job.setDefinition(defn)
    job.setDescription("CSC418 Lab Final - Containerised CI for the Assignment Submission Portal - FA23-BSE-048")
    job.addTrigger(new GitHubPushTrigger())
    job.save()
}
